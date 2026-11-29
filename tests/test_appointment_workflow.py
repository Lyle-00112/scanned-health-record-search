from appointment_workflow import AppointmentPacket, process_packet


class FakePipeline:
    def __init__(self, matches):
        self.matches = matches
        self.saved = []

    def ocr(self, pdf):
        return "follow-up appointment"

    def embed(self, text):
        return [0.1, 0.2]

    def upsert(self, collection, vector, record_id, text):
        self.saved.append((collection, record_id, text))

    def query(self, collection, vector):
        return self.matches


def test_matching_packet_is_ready_for_review():
    pipeline = FakePipeline([{"id": "apt-42"}])
    result = process_packet(AppointmentPacket("apt-42", "pdf"), pipeline)
    assert result == {"appointment_id": "apt-42", "state": "READY_FOR_REVIEW"}
    assert pipeline.saved == [("appointment-packets", "apt-42", "follow-up appointment")]


def test_empty_search_result_requires_manual_review():
    result = process_packet(AppointmentPacket("apt-43", "pdf"), FakePipeline([]))
    assert result["state"] == "NEEDS_MANUAL_REVIEW"
