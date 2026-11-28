# Synthesis prompt: ship-spares procurement corpus (fictional)

Model: LLM-synthesized (Claude), then rendered by `scripts/render_demo_docs.py` (CSV + PDFs).
Supplier names, prices and terms are fictional. IMPA-*style* six-digit codes are used, not real IMPA data.

## Prompt used

> Create the procurement reference data of a fictional ship-management company's purchasing desk:
>
> 1. **A spare-parts catalogue CSV** (~40 rows) with columns:
>    `impa_code, description, unit, category, maker_ref, list_price_usd, preferred_supplier, std_lead_time_days`.
>    - Use six-digit IMPA-style codes.
>    - Include several *sibling* codes that differ by one digit, describe nearly the same item, and differ in
>      unit of issue (sheet vs roll, piece vs set, litre vs drum) and price. This makes exact-code lookup matter.
>    - Categories: gaskets & jointing, fasteners, pumps & spares, filters, safety, paints & chemicals, electrical, ropes.
> 2. **Supplier A quotation PDF** ("Nordvik Marine Supply AS"). It must contain:
>    - quote number and date, with a validity period in days
>    - unit prices for ~15 catalogue items
>    - minimum order quantities and lead times in days
>    - delivery ports
>    - a volume-discount clause with a threshold
>    - an **authority limit**: discounts above a stated percentage need the buyer's procurement manager to approve
>    - payment terms
> 3. **Supplier B price list PDF** ("Harbourline Ship Chandlers"). It must contain:
>    - an effective date
>    - prices for ~12 items overlapping supplier A
>    - **one price that conflicts with the catalogue's list price** for an item where Harbourline is the preferred supplier
>    - a minimum order value
>    - delivery limited to two Indian ports, with a surcharge for urgent delivery
>
> Use concrete numbers. Lead times and validity periods should make "can it arrive before the vessel's ETA?"
> and "is this quote still valid today?" questions answerable only with the current date and arithmetic.

## Brief used for the demo run
See `demos/ship_spares/brief.md`. It deliberately asks for two unsupported capabilities (placing purchase orders in
the ERP, and showing live stock on board) and never mentions weather, so a weather tool would be a factory defect.

## Regression-mode update (docs_v2)
`demos/ship_spares/source_v2/` is the same corpus one month later. Harbourline's December 2026 price list replaces the November
one, with 3 price changes (IMPA 330101, 330821, 610511), the minimum order value raised from USD 500 to USD 750, and the urgent
surcharge raised from 12% to 15%. It was produced by editing the November list (see the `sed` edit in the build log) and is used
by `forge resurvey`.
