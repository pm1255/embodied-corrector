import json
import pytest
from dataclasses import replace
from ec_verl.schema import Example, check_split, load_examples, parse_response
from ec_verl.prompts import messages


def test_source_and_id_leakage(tmp_path):
    payload = dict(
        id="a",
        source_trajectory="s",
        domain="operation",
        task="task",
        previous_subtask="",
        observation="observation",
    )
    file = tmp_path / "records.jsonl"
    file.write_text(json.dumps(payload))
    (row,) = load_examples(file, require_target=False)
    other = replace(row, id="b", source_trajectory="t")
    check_split([row], [other])
    with pytest.raises(ValueError, match="leakage"):
        check_split([row], [replace(other, source_trajectory=row.source_trajectory)])
    with pytest.raises(ValueError, match="leakage"):
        check_split([row], [replace(other, id=row.id)])


def test_labels_never_in_deployment_prompt():
    e = Example("a", "s", "navigation", "task", "", "observation")
    original = messages(e)
    e.target = {"Judge": "failure", "Cause": "PRIVATE_SENTINEL"}
    assert messages(e) == original and "PRIVATE_SENTINEL" not in json.dumps(messages(e))
    assert "PRIVATE_SENTINEL" in json.dumps(messages(e, "sft_plan"))


def test_parser_rejects_duplicate_fields():
    x = "Judge: failure\nCause: missed grasp\nSub: grasp\nFine: verify\nCause: invented"
    assert parse_response(x) is None


def test_deployment_json_normalization_preserves_fields():
    from ec_verl.schema import normalize_deployed_response

    target = {
        "Judge": "failure",
        "Cause": "Object is not visible.",
        "Sub": "Approach the counter.",
        "Fine": "Move closer and verify visibility.",
    }
    text, fields = normalize_deployed_response(json.dumps(target))
    assert fields == target and parse_response(text) == target


def test_deployment_json_rejects_ambiguous_or_incomplete_fields():
    from ec_verl.schema import normalize_deployed_response

    for text in [
        '{"Judge":"failure","Judge":"success"}',
        '{"Judge":"failure"}',
        '{"Judge":true,"Cause":"x","Sub":"y","Fine":"z"}',
    ]:
        assert normalize_deployed_response(text) == (text, None)
