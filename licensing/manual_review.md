# Manual licensing review

This is an audit handoff, not a legal determination or an approval record.
Licensing findings are tracked for manual follow-up and do not block model
or release promotion in this repository.
Record manual decisions in the licensing registry/conflicts files, then
rerun this script to refresh this generated report.

Registry assets: 25
Unresolved conflicts: 7
Locked dependencies missing registry entries: 0

All locked dependencies have registry entries.

## raabin-wbc-licensing

- Asset: dataset-raabin-wbc — Raabin-WBC
- Version: 1
- Status: manual_review_required
- Issue: Official dataset-specific licence or terms could not be identified from repository metadata.
- Manual follow-up: Project owner must obtain and record the exact terms before commercial use.
- Evidence: https://www.raabindata.com/free-data/

## yolov8n-commercial-network-use

- Asset: code-yolov8n — Ultralytics YOLOv8n implementation
- Version: 8.4.198
- Status: commercial_use_restricted
- Issue: The implementation is declared under AGPL-3.0, and downstream network-service obligations may apply.
- Manual follow-up: Obtain legal review or a commercial licence if the implementation remains in the release.
- Evidence: https://github.com/ultralytics/ultralytics/blob/main/LICENSE, https://opensource.org/license/agpl-3.0

## yolov8n-weights

- Asset: weights-yolov8n — YOLOv8n pretrained weights
- Version: 8.4.198
- Status: manual_review_required
- Issue: Pretrained weight terms are separate from the implementation licence and remain unverified.
- Manual follow-up: Verify checkpoint-specific terms and record commercial permission.
- Evidence: https://github.com/ultralytics/ultralytics

## foundation-encoder-terms

- Asset: foundation-encoder-group
- Version: unpinned
- Status: manual_review_required
- Issue: Official implementation revisions and weight licences are not pinned or documented.
- Manual follow-up: Record each official revision, implementation licence, weight licence, access agreement, and commercial terms.
- Evidence: https://huggingface.co/api/models/MahmoodLab/UNI, https://huggingface.co/api/models/MahmoodLab/CONCH, https://huggingface.co/api/models/owkin/phikon, https://api.github.com/repos/mahmoodlab/CLAM/commits/master

## uni-commercial-terms

- Asset: model-uni — UNI
- Version: b55a5ec6cade1a39edfe6534189a9b8ca7a022f0
- Status: commercial_use_restricted
- Issue: UNI is licensed CC-BY-NC-ND 4.0 and explicitly prohibits commercial use and redistribution without prior approval.
- Manual follow-up: Obtain written commercial permission and record the exact approved scope before release.
- Evidence: https://huggingface.co/api/models/MahmoodLab/UNI, https://huggingface.co/MahmoodLab/UNI

## conch-commercial-terms

- Asset: model-conch — CONCH
- Version: f9ca9f877171a28ade80228fb195ac5d79003357
- Status: commercial_use_restricted
- Issue: CONCH is licensed CC-BY-NC-ND 4.0 and prohibits commercial use and redistribution without prior approval.
- Manual follow-up: Obtain written commercial permission and record the exact approved scope before release.
- Evidence: https://huggingface.co/api/models/MahmoodLab/CONCH, https://huggingface.co/MahmoodLab/CONCH

## phikon-commercial-terms

- Asset: model-phikon — Phikon
- Version: 057cc0295895c2df3dd7681a89680da6015cbefe
- Status: commercial_use_restricted
- Issue: Phikon is governed by an Owkin non-commercial licence limited to non-profit entities.
- Manual follow-up: Negotiate and record a separate commercial agreement before release.
- Evidence: https://huggingface.co/api/models/owkin/phikon, https://raw.githubusercontent.com/owkin/HistoSSLscaling/main/LICENSE.txt
