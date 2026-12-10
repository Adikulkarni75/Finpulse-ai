import pytest

from app.services.ingestion import guess_mapping, read_csv


def test_guess_mapping_standard_names():
    mapping = guess_mapping(["feedback_id", "created_at", "customer_message", "product"])
    assert mapping["external_id"] == "feedback_id"
    assert mapping["message"] == "customer_message"
    assert mapping["created_at"] == "created_at"


def test_guess_mapping_alternative_names():
    mapping = guess_mapping(["Ticket_ID", "Date", "Comment", "Source"])
    assert mapping["external_id"] == "Ticket_ID"
    assert mapping["created_at"] == "Date"
    assert mapping["message"] == "Comment"
    assert mapping["channel"] == "Source"


def test_guess_mapping_missing_columns_are_left_out():
    mapping = guess_mapping(["text"])
    assert mapping == {"message": "text"}


def test_read_csv_empty_file_raises():
    with pytest.raises(ValueError, match="empty"):
        read_csv(b"")


def test_read_csv_header_only_raises():
    with pytest.raises(ValueError, match="no rows"):
        read_csv(b"message,date\n")


def test_read_csv_valid_file():
    df = read_csv(b"message,date\nhello,2026-01-01\n")
    assert len(df) == 1
    assert list(df.columns) == ["message", "date"]