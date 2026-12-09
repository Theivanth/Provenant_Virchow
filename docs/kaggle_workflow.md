# Kaggle workflow

Stage 1 does not submit Kaggle jobs. Later stages will package validated experiment
inputs, launch through the Kaggle API/CLI, and retrieve outputs.

Stage 3 provides local-only packaging and explicit Kaggle submission:

```powershell
python scripts\prepare_experiment.py configs\experiments\baseline.yaml
python scripts\submit_kaggle.py --experiment experiments\TXL_PBC_YOLOV8N_SEED42_001
python scripts\collect_results.py result.zip TXL_PBC_YOLOV8N_SEED42_001
```

Set Kaggle credentials only through the environment. `submit_kaggle.py` does not
send credentials to the kernel and returns a manual fallback if credentials are absent.

The reusable runner is `kaggle/runners/run_experiment.py`. It validates the
configuration, applies the fixed seed, selects CUDA/XPU/CPU, records hardware and
Git provenance, and creates the reproducibility manifest. Dataset-specific execution
is integrated in Stage 5.

