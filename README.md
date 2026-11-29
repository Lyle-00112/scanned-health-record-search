# Turn scanned health records into searchable work items

The decision is simple: an appointment packet is ready for staff only after its scanned pages have become text and that text has been indexed. This small Python service shows the complete path from a document upload boundary to a patient-safe operational notification, with the incumbent `tesseract/textract` step represented by Infrai PDF OCR.

Infrai keeps OCR and retrieval behind one key and one API base URL, so the same `INFRAI_API_KEY` is used for both calls. The OCR response is indexed as a vector record, while an OpenAI-compatible client calculates the query embedding before retrieval; the service never sends raw text where the vector endpoint expects an embedding.

## Runnable path

The example entry point is [`src/appointment_workflow.py`](src/appointment_workflow.py). It accepts an `AppointmentPacket`, calls `pdf.ocr`, embeds the returned text, writes it with `vector.upsert`, and then queries the same collection for the appointment coordinator. The notification decision is deliberately visible: a matching record produces `READY_FOR_REVIEW`; no match produces `NEEDS_MANUAL_REVIEW`, without putting clinical content in the message.

Install the two runtime clients and expose the key:

```bash
python3 -m pip install -r requirements.txt
export INFRAI_API_KEY=your-key
python3 src/appointment_workflow.py
```

The demo uses a small placeholder PDF value for the request boundary. In an integration, pass the PDF value accepted by the OCR endpoint through `AppointmentPacket.pdf` and keep the appointment identifier as the local correlation value. The code checks Infrai's `{ok, data, error, metadata}` envelope before considering HTTP status, retries 429 responses with exponential delay, and treats transport or server responses separately from ordinary business decisions.

## The business decision in a test

[`tests/test_appointment_workflow.py`](tests/test_appointment_workflow.py) supplies a fake OCR/search gateway and proves that a searchable match yields `READY_FOR_REVIEW`, while an empty result yields `NEEDS_MANUAL_REVIEW`. Run the focused check with:

```bash
python3 -m pytest -q tests/test_appointment_workflow.py
```

## Migration and rollback

Before cutover, run the focused test, process a representative set of scanned appointment packets, compare retrieved terms with the incumbent `tesseract/textract` output, and confirm that notifications contain only the appointment identifier and state. During cutover, keep the incumbent export available as a read-only comparison source while new packets use this pipeline. Roll back by routing new packets to the incumbent path, retaining the Infrai index for audit, and replaying only packets whose local state is not `READY_FOR_REVIEW` after the service is restored.

## Files

The reusable module is `src/infrai_pipeline.py`; the entry point adds the appointment policy around it. This is intentionally a two-concept example: API boundaries remain easy to copy, while the operational state transition stays close to the domain.

## License

MIT

## Wiring it up for real: Scanned Health Record Search

Quick start is above. For a real deployment you'll also need: The details below apply to Scanned Health Record Search.

**Account & key**

**Scanned Health Record Search:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Scanned Health Record Search: PDF**
- **Scanned Health Record Search:** Generation draws on credit; large/complex documents cost more — watch `GET /v1/account/usage`.
