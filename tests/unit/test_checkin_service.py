def test_scan_attendee_creates_pending(service):
    record, created = service.scan_attendee("A1")
    assert created is True
    assert record.status.value == "pending"
    assert record.print_job_id is not None

def test_scan_attendee_duplicate_does_not_create_new_job(service):
    record1, created1 = service.scan_attendee("A2")
    record2, created2 = service.scan_attendee("A2")
    assert created1 is True
    assert created2 is False
    assert record1.print_job_id == record2.print_job_id