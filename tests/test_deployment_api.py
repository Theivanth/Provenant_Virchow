import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from deployment.api.app import create_app
from provenant_virchow.runtime import InferenceRuntime, load_runtime


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class DeploymentApiTests(unittest.TestCase):
    def test_not_ready_without_runtime(self) -> None:
        client = TestClient(create_app(api_token="test-token"))
        self.assertEqual(client.get("/health").status_code, 200)
        self.assertEqual(client.get("/ready").status_code, 503)
        prediction = client.post(
            "/v1/predict",
            headers={"Authorization": "Bearer test-token"},
            json={"inputs": [{"image": "opaque-input"}]},
        )
        self.assertEqual(prediction.status_code, 503)

    def test_runtime_loader_rejects_nonproduction_release(self) -> None:
        with self.assertRaisesRegex(ValueError, "Only a production release"):
            load_runtime(
                PROJECT_ROOT / "releases" / "release-template.yaml",
                lambda manifest, checkpoint: lambda inputs: [{"ok": True}],
            )

    def test_authenticated_versioned_inference_and_metrics(self) -> None:
        runtime = InferenceRuntime(
            model_id="virchow",
            model_version="1.2.0",
            release_id="virchow-1.2.0",
            predict=lambda inputs: [{"result": len(inputs)}],
            metrics_collector=lambda: {"gpu_utilization_percent": 37},
        )
        client = TestClient(create_app(runtime=runtime, api_token="test-token"))
        headers = {"Authorization": "Bearer test-token"}

        self.assertEqual(client.get("/ready").status_code, 200)
        self.assertEqual(client.get("/v1/version", headers=headers).json(), {
            "model_id": "virchow",
            "model_version": "1.2.0",
            "release_id": "virchow-1.2.0",
        })
        response = client.post(
            "/v1/predict",
            headers=headers,
            json={"inputs": [{"image": "opaque-input"}]},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["predictions"], [{"result": 1}])
        self.assertEqual(response.json()["release_id"], "virchow-1.2.0")
        self.assertIn("X-Request-ID", response.headers)

        metrics = client.get("/metrics", headers=headers).json()
        self.assertGreater(metrics["requests_total"], 0)
        self.assertEqual(
            metrics["runtime_resources"]["gpu_utilization_percent"],
            37,
        )

    def test_inference_requires_authentication_and_valid_inputs(self) -> None:
        runtime = InferenceRuntime(
            model_id="virchow",
            model_version="1.2.0",
            release_id="virchow-1.2.0",
            predict=lambda inputs: [{"result": "ok"}],
        )
        client = TestClient(create_app(runtime=runtime, api_token="test-token"))
        self.assertEqual(
            client.post("/v1/predict", json={"inputs": [{"x": 1}]}).status_code,
            401,
        )
        response = client.post(
            "/v1/predict",
            headers={"Authorization": "Bearer test-token"},
            json={"inputs": []},
        )
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
