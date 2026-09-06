import json

from app import (
    build_bracket_plan,
    bracket_plan_from_template,
    calculate_tournament_max_teams,
    default_bracket_plan,
    first_bracket_match_count,
    parse_bracket_config,
    serialize_bracket_config,
)


def test_tournament_capacity_is_calculated_by_mode_and_first_round_size():
    assert calculate_tournament_max_teams('solo') == 48
    assert calculate_tournament_max_teams('duo', 3) == 72
    assert calculate_tournament_max_teams('squad', 4) == 48
    assert calculate_tournament_max_teams('solo', 4) == 192


def test_template_three_capacity_uses_semifinal_as_first_stage():
    plan = bracket_plan_from_template('template_3')

    assert first_bracket_match_count(plan) == 4
    assert calculate_tournament_max_teams('solo', first_bracket_match_count(plan)) == 192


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


def test_build_bracket_plan_reads_round_schedule_from_form():
    form_data = {
        'rounds_config': json.dumps([
            {'name': 'Qualifier Round', 'matches': [
                {'title': 'Match 1', 'start_date': '2026-09-05T16:00'},
                {'title': 'Match 2', 'start_date': '2026-09-05T17:00'},
                {'title': 'Match 3', 'start_date': '2026-09-05T18:00'},
            ]},
            {'name': 'Semi Final', 'matches': [
                {'title': 'Match 1', 'start_date': '2026-09-05T20:00'},
                {'title': 'Match 2', 'start_date': '2026-09-05T21:00'},
            ]},
            {'name': 'Final', 'matches': [
                {'title': 'Match 1', 'start_date': '2026-09-05T22:00'},
            ]},
        ]),
        'semifinal_name': 'Semi Final',
        'final_name': 'Final',
    }

    plan = build_bracket_plan(form_data)
    assert plan[0]['type'] == 'round'
    assert plan[0]['title'] == 'Qualifier Round'
    assert len(plan[0]['matches']) == 3
    assert plan[0]['matches'][0]['start_date'] == '2026-09-05T16:00'
    assert plan[2]['title'] == 'Final'


def test_parse_and_serialize_round_trip():
    plan = [
        {'type': 'qualifier', 'title': 'Qualifier A', 'status': 'upcoming'},
        {'type': 'semifinal', 'title': 'Semi Final', 'status': 'upcoming'},
        {'type': 'final', 'title': 'Final', 'status': 'upcoming'},
    ]

    serialized = serialize_bracket_config(plan)
    parsed = parse_bracket_config(serialized)

    assert parsed == plan
