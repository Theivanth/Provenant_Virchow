# Model lifecycle

## Lifecycle states

The model registry uses these explicit states:

- `research`
- `candidate`
- `validation`
- `approval_pending`
- `approved`
- `production`
- `deprecated`
- `rejected`

States are represented in machine-readable model registry records.

## Promotion rules

| From | To | Required evidence |
|---|---|---|
| research | candidate | Completed experiment and comparative evaluation |
| candidate | validation | Explicit candidate selection and validation plan |
| validation | approval_pending | Technical validation report |
| approval_pending | approved | Technical, licence, and commercial approvals |
| approved | production | Release manifest and deployment approval |

Approval records must identify the reviewer, date, evidence, and decision.
A licensing restriction or unresolved commercial-use question prevents
approval for intended commercial use.

## Model classes

- **Research model:** used only for experimentation.
- **Candidate model:** promising and under final architecture consideration.
- **Final Virchow model:** selected, versioned model intended for deployment.
- **Production release:** approved, packaged, deployable Virchow model.
