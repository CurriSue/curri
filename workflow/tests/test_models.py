from curri_workflow.models import IngestionInput


def test_webhook_input_ignores_additional_request_fields() -> None:
    input = IngestionInput.model_validate(
        {
            "method": "POST",
            "headers": {"x-github-event": "push"},
            "body": {"ref": "refs/heads/main"},
            "raw_body": "{}",
            "query_params": {},
        }
    )

    assert input.method == "POST"
    assert input.body == {"ref": "refs/heads/main"}
    assert input.backfill is False


def test_manual_backfill_defaults() -> None:
    input = IngestionInput.model_validate({"backfill": True})

    assert input.offset == 0
    assert input.max_files is None
    assert input.source_paths == []
