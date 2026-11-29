"""Appointment packet workflow: OCR, index, retrieve, then notify safely."""

from dataclasses import dataclass
from typing import Any

from infrai_pipeline import InfraiPipeline


@dataclass(frozen=True)
class AppointmentPacket:
    appointment_id: str
    pdf: str
    collection: str = "appointment-packets"


def notification_for(appointment_id: str, matches: Any) -> dict[str, str]:
    """Expose an operational state without copying document text into a notice."""
    found = bool(matches)
    return {"appointment_id": appointment_id, "state": "READY_FOR_REVIEW" if found else "NEEDS_MANUAL_REVIEW"}


def process_packet(packet: AppointmentPacket, pipeline: InfraiPipeline) -> dict[str, str]:
    ocr_result = pipeline.ocr(packet.pdf)
    text = ocr_result if isinstance(ocr_result, str) else json_text(ocr_result)
    vector = pipeline.embed(text)
    pipeline.upsert(packet.collection, vector, packet.appointment_id, text)
    matches = pipeline.query(packet.collection, vector)
    return notification_for(packet.appointment_id, matches)


def json_text(value: Any) -> str:
    """Keep the response data opaque to this example while making it embeddable."""
    import json

    return json.dumps(value, sort_keys=True)


if __name__ == "__main__":
    packet = AppointmentPacket(
        appointment_id="apt-demo-001",
        pdf=(
            "JVBERi0xLjQKMSAwIG9iago8PCAvVHlwZSAvQ2F0YWxvZyAvUGFnZXMgMiAwIFIgPj4K"
            "ZW5kb2JqCjIgMCBvYmoKPDwgL1R5cGUgL1BhZ2VzIC9LaWRzIFszIDAgUl0gL0NvdW50"
            "IDEgPj4KZW5kb2JqCjMgMCBvYmoKPDwgL1R5cGUgL1BhZ2UgL1BhcmVudCAyIDAgUiAv"
            "TWVkaWFCb3ggWzAgMCAxMDAgMTAwXSA+PgplbmRvYmoKeHJlZgowIDQKMDAwMDAwMDAw"
            "MCA2NTUzNSBmIAowMDAwMDAwMDEwIDAwMDAwIG4gCjAwMDAwMDAwNjkgMDAwMDAgbiAK"
            "MDAwMDAwMDEyOCAwMDAwMCBuIAp0cmFpbGVyCjw8IC9Sb290IDEgMCBSIC9TaXplIDQg"
            "Pj4Kc3RhcnR4cmVmCjE5NQolJUVPRgo="
        ),
    )
    print(process_packet(packet, InfraiPipeline()))
