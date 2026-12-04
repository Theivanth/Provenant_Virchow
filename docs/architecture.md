# Architecture

The fixed pipeline is:

Dataset -> validation and preprocessing -> tiling/patch extraction -> model/feature
encoder -> task learning or aggregation -> evaluation -> reproducibility report.

Stage 1 establishes the repository and configuration scaffold. Existing pipelines
remain unchanged until each shared foundation is tested.

