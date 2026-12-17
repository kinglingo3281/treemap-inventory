# Evidence review

A pass can need another look even when the detector finds nothing. The queue therefore always includes a full-pass item for each lens with previews. Use the slider to inspect a frame and mark where a second look is needed. The amber line marks the proposed column. It is not a segmentation boundary.

## Decision flow

1. For a possible trunk, inspect neighbouring views for repeated objects, poles, shadows and occlusion. A reviewer can dismiss, submit or request a revisit. Include a reason with every action.
2. A second reviewer code can approve a sighting. A reviewer can also return it for another look. Approval records a decision about the evidence. It does not add a tree to an inventory.
3. A revisit request records a frame and instructions. Record the return visit and route it to a different reviewer code for closure. A second visit can still leave the view blocked. Request another revisit or keep it unresolved.
4. Reopen a decision to correct it. Export the event list and keep it with the original evidence folder. Resume validates the report and image digest, item references and event sequence before replacing the session.

Decisions live in browser memory until export. Typed notes must be recorded before switching items. Reviewer codes are self-declared. A file can be edited or lost. There is no authenticated audit trail, automatic conflict merge, device synchronization, signed completion, media redaction or retention enforcement.

## Product boundary

The longer workflow covers location capture, asset tracking, inspections, audits and crew completion. The browser desk handles evidence review and revisit decisions. It assumes no vendor integration or customer schema.

The [local journal](../inventory/README.md) now separates a persistent tree ID from its observations and links inspections, assignments and returns. The browser exports decisions for explicit import. Cross-device reconciliation is still pending. Preserve explicitly unresolved cases and a history of corrections. Test export against a documented interchange schema before claiming compatibility with any outside system.
