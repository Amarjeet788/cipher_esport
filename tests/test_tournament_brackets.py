from app import build_bracket_plan, default_bracket_plan, parse_bracket_config, serialize_bracket_config


def test_default_bracket_plan_contains_required_stages():
    plan = default_bracket_plan()
    assert [item['type'] for item in plan] == ['qualifier', 'qualifier', 'semifinal', 'final']
    assert plan[0]['title'] == 'Qualifier 1'
    assert plan[-1]['title'] == 'Final'


def test_build_bracket_plan_reads_custom_names_from_form():
    form_data = {
        'qualifier_rounds': 'Open Qualifier, Closed Qualifier',
        'semifinal_name': 'Semi Final',
        'final_name': 'Grand Final',
    }

    plan = build_bracket_plan(form_data)

    assert [item['title'] for item in plan if item['type'] == 'qualifier'] == ['Open Qualifier', 'Closed Qualifier']
    assert [item['title'] for item in plan if item['type'] == 'semifinal'][0] == 'Semi Final'
    assert [item['title'] for item in plan if item['type'] == 'final'][0] == 'Grand Final'


def test_parse_and_serialize_round_trip():
    plan = [
        {'type': 'qualifier', 'title': 'Qualifier A', 'status': 'upcoming'},
        {'type': 'semifinal', 'title': 'Semi Final', 'status': 'upcoming'},
        {'type': 'final', 'title': 'Final', 'status': 'upcoming'},
    ]

    serialized = serialize_bracket_config(plan)
    parsed = parse_bracket_config(serialized)

    assert parsed == plan
