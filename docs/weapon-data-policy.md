# Weapon and platform data policy

The catalog is **informational and attribution-based**. It records what public sources have
published about systems referenced in reporting, with the citation attached.

## What the catalog may contain

Descriptive, publicly documented reference information: canonical and native names, aliases and
reporting names, family and role, country of origin, manufacturer, public introduction year,
service status, publicly reported operators, publicly stated dimensions and performance figures,
guidance and navigation categories as publicly described, recognition notes and visual
characteristics — each with the source that published it.

## What the catalog must never contain

- Fabrication, assembly or manufacturing information
- Component recipes, energetic materials or fuzing detail
- Warhead or guidance-system design information
- Guidance-system programming information
- Tactical employment recommendations
- Analysis of how to defeat, evade or degrade any specific system
- Any figure calculated rather than published

## Handling conflicting figures

Publications disagree about ranges, speeds and accuracies, often substantially and often for
political reasons. Therefore:

- **Store the supporting source for every technical field.**
- **Preserve conflicting published values.** Both figures are kept, with their sources.
- **Never silently average incompatible values.** An average of two contested numbers is a third
  number nobody published.
- **Mark manufacturer claims as manufacturer claims**, and state claims as state claims.
- **Distinguish estimated performance from officially published performance.**
- **Never calculate unpublished performance**, and never infer classified capability.

Every catalog view displays a *"Specifications are source-reported"* notice.

## Empty is better than estimated

A field with no reliable public source is left **empty**. The application handles unknown fields
gracefully everywhere. An estimate presented in a specification table becomes a fact the moment
someone quotes it, so estimates do not go in the table.

The seeded catalog contains only a small number of clearly attributed example records for pipeline
testing, each explicitly marked as a seed record rather than a verified dossier.

## Event-to-weapon association

Associations are **candidates**, never confirmations. Each records:

- the event and weapon system
- the relationship (attack weapon, interceptor, launch platform, delivery platform, targeted
  platform, defensive system, claimed weapon, candidate weapon)
- an identification status and confidence
- who or what identified it (source, analyst, or model)
- the supporting phrase, and any contradictory evidence

Match confidence is capped at **0.9** in both the automatic matcher and the admin API, so an
association is structurally always a candidate. `TYPE_CONFIRMED` is never produced automatically.

One event may legitimately carry several candidate weapons, conflicting identifications, an
unknown family, a delivery platform separate from its munition, or both an interceptor and an
incoming weapon. The data model supports all of these; a guessed weapon is never shown as
confirmed.

## Importing catalog data

The admin importer accepts CSV or JSON with source columns. Records without a source citation are
imported with the citation field empty rather than being rejected outright — but they display as
uncited, which is the honest presentation.
