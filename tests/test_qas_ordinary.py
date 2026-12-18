# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Check fictional qualified ACP rosters against the September 2026 reference."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce.qas_ordinary import (
    Pattern,
    QasCalendar,
    QasEngagement,
    QasFortnight,
    QasIncrementRequest,
    QasOrdinaryRequest,
    ShowDistrict,
    price_qas_increment,
    price_qas_ordinary,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from microcosting_healthworkforce.unit_quotes_cli import (
    QasIncrementRun,
    QasOrdinaryRun,
    main,
)
from tests.checks import assert_that
from tests.test_unit_quotes_cli import inputs

_ROOT = Path(__file__).resolve().parents[1]
_START = date(2026, 9, 7)
_RATE = Fraction(3582, 76)


def _release() -> UnitQuoteRelease:
    path = _ROOT / "examples/dapane/qas-acp-qualified-release.json"
    return UnitQuoteRelease.model_validate_json(path.read_bytes())


def _shift(day: int, minutes: int = 480, *, holiday: bool = False) -> QasEngagement:
    start = datetime(2026, 9, 6, 22, tzinfo=UTC) + timedelta(days=day)
    return QasEngagement(
        starts_at=start,
        ends_at=start + timedelta(minutes=minutes),
        public_holiday=holiday,
    )


def _request(*periods: QasFortnight) -> QasOrdinaryRequest:
    return QasOrdinaryRequest(
        mode="qas_ordinary",
        quote_id=_release().quotes[0].quote_id,
        basis="Fictional single appointment with separately reviewed ordinary hours.",
        review="complete_day_rosters_no_aggregation",
        periods=periods,
    )


def test_two_full_time_rosters(tmp_path: Path) -> None:
    """Equal fortnight pay, with four hours banked only on the 40-hour pattern."""
    weekdays = (0, 1, 2, 3, 4, 7, 8, 9, 10, 11)
    first = QasFortnight(
        starts_on=_START,
        pattern="full_time_40",
        engagements=tuple(_shift(day) for day in weekdays),
    )
    second = QasFortnight(
        starts_on=_START + timedelta(weeks=2),
        pattern="requested_38",
        engagements=tuple(_shift(day + 14, 456) for day in weekdays),
    )
    request = _request(first, second)
    result = price_qas_ordinary(_release(), request)
    assert_that([p.worked_hours for p in result.periods] == [80, 76])
    assert_that([p.paid_hours for p in result.periods] == [76, 76])
    assert_that([p.accrued_hours for p in result.periods] == [4, 0])
    assert_that([row.cost for row in result.ledger.rows] == [3582, 3582])
    raw = request.model_dump_json()
    args, output = inputs(tmp_path, raw, _release())
    assert_that(main(args) == 0)
    run = TypeAdapter(QasOrdinaryRun).validate_json(output.read_bytes())
    assert_that(run.request_sha256 == sha256(raw.encode()).hexdigest())
    assert_that(run.result == result)


def _period(*shifts: QasEngagement, pattern: Pattern = "casual") -> QasFortnight:
    return QasFortnight(starts_on=_START, pattern=pattern, engagements=shifts)


def test_casual_penalty_bases() -> None:
    """Each call stands alone, Saturday compounds and Sunday replaces."""
    morning = _shift(0, 30)
    afternoon = QasEngagement(
        starts_at=morning.starts_at + timedelta(hours=6),
        ends_at=morning.starts_at + timedelta(hours=7),
        public_holiday=False,
    )
    period = _period(
        morning,
        afternoon,
        _shift(5, 180),
        _shift(6, 150),
    )
    result = price_qas_ordinary(_release(), _request(period))
    row = result.periods[0]
    assert_that(row.worked_hours == Fraction(7))
    assert_that(row.paid_hours == Fraction(19, 2))
    assert_that(row.accrued_hours == 0)
    assert_that(row.loading_equivalent_hours == Fraction(7, 4))
    assert_that(row.penalty_equivalent_hours == Fraction(35, 8))
    assert_that(result.ledger.total == _RATE * (5 + Fraction(45, 8) + 5))


def test_part_time_elected_hours() -> None:
    """The written election can reach 76 without accruing or paying twice."""
    regular = tuple(_shift(day) for day in (0, 1, 2, 3, 4, 7, 8, 9, 10))
    election = _shift(11, 240).model_copy(update={"written_additional": True})
    result = price_qas_ordinary(
        _release(),
        _request(
            _period(*regular, election, pattern="part_time"),
        ),
    )
    row = result.periods[0]
    assert_that((row.additional_hours, row.paid_hours) == (4, 76))
    assert_that(row.accrued_hours == 0 and result.ledger.total == _RATE * 76)
    with pytest.raises(ValueError, match="regular and additional"):
        price_qas_ordinary(
            _release(),
            _request(
                _period(*regular, _shift(11, 240), pattern="part_time"),
            ),
        )


@pytest.mark.parametrize(
    ("period", "message"),
    [
        (_period(_shift(0), pattern="requested_38"), "full-time roster"),
        (_period(_shift(1, 90), pattern="part_time"), "ordinary weekdays"),
        (_period(_shift(6), pattern="part_time"), "ordinary weekdays"),
        (_period(_shift(0, holiday=True), pattern="part_time"), "Public holiday"),
        (_period(_shift(0), _shift(0)), "positive gap"),
        (_period(_shift(-1)), "Brisbane daytime"),
        (_period(_shift(14)), "Brisbane daytime"),
        (_period(_shift(0, 601)), "Brisbane daytime"),
        (
            _period(_shift(0).model_copy(update={"written_additional": True})),
            "election",
        ),
        (_period(*(_shift(day) for day in range(10))), "regular and additional"),
        (_period(_shift(5, 60, holiday=True)), "Public holiday"),
    ],
)
def test_unsupported_rosters(period: QasFortnight, message: str) -> None:
    """No silent extrapolation to shifts, overtime or incompatible assumptions."""
    with pytest.raises(ValueError, match=message):
        price_qas_ordinary(_release(), _request(period))


def test_period_sequence() -> None:
    """Apply exclusive horizons to the whole period and keep appointments apart."""
    first = _period(_shift(0))
    late = first.model_copy(update={"starts_on": date(2026, 11, 19)})
    second = QasFortnight(
        starts_on=_START + timedelta(weeks=2),
        pattern="part_time",
        engagements=(_shift(14),),
    )
    for periods, message in (
        ((first, first), "disjoint"),
        ((late,), "Whole fortnight"),
        ((first, second), "employment bases"),
    ):
        with pytest.raises(ValueError, match=message):
            price_qas_ordinary(_release(), _request(*periods))


def test_reject_foreign_references_and_modified_rates(tmp_path: Path) -> None:
    """Recheck copied objects and fail before CLI output for the annual quote."""
    release = _release()
    request = _request(_period(_shift(0)))
    wrong = release.quotes[0].model_copy(update={"amount": Decimal(3583)})
    for other in (
        release.model_copy(update={"quotes": (wrong,)}),
        release.model_copy(update={"currency": "USD"}),
    ):
        with pytest.raises(ValueError, match="fortnight reference"):
            price_qas_ordinary(other, request)
    annual = request.model_copy(update={"quote_id": release.quotes[1].quote_id})
    args, output = inputs(tmp_path, annual.model_dump_json(), release)
    with pytest.raises(SystemExit):
        main(args)
    assert_that(not output.exists())


def test_packaged_example_and_editions() -> None:
    """Match the example to published instrument digests and exact pay."""
    raw = (_ROOT / "examples/dapane/qas-acp-ordinary-request.json").read_bytes()
    request = QasOrdinaryRequest.model_validate_json(raw)
    result = price_qas_ordinary(_release(), request)
    sources = SourceRegistry.model_validate_json(
        (_ROOT / "conductor/reviews/workforce-qas-instruments.json").read_bytes(),
    )
    digests = {source.source_id: source.sha256 for source in sources.records}
    assert_that(result.agreement_sha256 == digests["qas-2025-certified-agreement"])
    assert_that(result.award_sha256 == digests["qas-2016-award-20260901-reprint"])
    assert_that(result.ledger.total == _RATE * Fraction(97, 8))


def test_exact_last_fortnight_and_fractional_minute() -> None:
    """The last included day and a nonterminating unit fraction stay exact."""
    shift = _shift(85, 125)
    period = QasFortnight(
        starts_on=date(2026, 11, 18),
        pattern="part_time",
        engagements=(shift,),
    )
    result = price_qas_ordinary(_release(), _request(period))
    assert_that(result.ledger.total == _RATE * Fraction(25, 12))
    assert_that(result.periods[0].ends_on == date(2026, 12, 2))


_HELD = date(2026, 12, 17)


def _rates() -> UnitQuoteRelease:
    return _release().model_copy(
        update={"release_id": "synthetic-qas-calendar-20261217", "as_known_on": _HELD},
    )


def _example() -> QasOrdinaryRequest:
    raw = (_ROOT / "examples/dapane/qas-acp-holiday-request.json").read_bytes()
    return QasOrdinaryRequest.model_validate_json(raw)


def test_holiday_example(tmp_path: Path) -> None:
    """A short show day earns the minimum. The longer state holiday pays all hours."""
    request = _example()
    raw = request.model_dump_json()
    args, output = inputs(tmp_path, raw, _rates())
    assert_that(main(args) == 0)
    run = TypeAdapter(QasOrdinaryRun).validate_json(output.read_bytes())
    result = run.result
    assert_that(run.request_sha256 == sha256(raw.encode()).hexdigest())
    assert_that(result == price_qas_ordinary(_rates(), request))
    assert_that(result.calendar == request.calendar)
    assert_that(result.rule_id == "qas_acp_calendar_20261217_v1")
    registry = (
        _ROOT / "conductor/reviews/workforce-qas-holiday-sources.json"
    ).read_bytes()
    assert_that(result.calendar_sha256 == sha256(registry).hexdigest())
    for source in SourceRegistry.model_validate_json(registry).records:
        source.require_retrieved_by(_HELD).require_published_by(_HELD)
    show, state = result.periods
    assert_that(
        (show.worked_hours, show.paid_hours, show.penalty_equivalent_hours)
        == (2, 4, 6),
    )
    assert_that(
        (state.worked_hours, state.paid_hours, state.penalty_equivalent_hours)
        == (6, 6, 9),
    )
    assert_that([row.cost for row in result.ledger.rows] == [_RATE * 10, _RATE * 15])
    assert_that(result.ledger.total == _RATE * 25)


def _calendar(
    district: ShowDistrict = "noosa_shire",
    *,
    extra: bool = False,
) -> QasCalendar:
    return QasCalendar(
        show_district=district,
        show_day_already_paid=False,
        additional_leave_49_3=extra,
    )


@pytest.mark.parametrize(
    ("district", "offset"),
    [
        ("barcaldine_township", 2),
        ("jericho_township", 2),
        ("aramac_township", 2),
        ("isisford_or_yaraka", 2),
        ("noosa_shire", 4),
        ("quilpie_shire", 4),
        ("torres_shire", 11),
        ("torres_strait_island_excluding_cairns", 11),
        ("northern_peninsula_area", 18),
        ("collinsville_gazetted_district", 57),
    ],
)
def test_gazetted_show_days(district: ShowDistrict, offset: int) -> None:
    """Check each Brisbane date across the UTC boundary."""
    shift = _shift(offset, 61, holiday=True)
    period = _period(shift, pattern="part_time").model_copy(
        update={"starts_on": date(2026, 9, 7) + timedelta(days=(offset // 14) * 14)},
    )
    request = _request(period).model_copy(
        update={"calendar": _calendar(district, extra=True)},
    )
    result = price_qas_ordinary(_rates(), request)
    assert_that(result.ledger.total == _RATE * 6)
    assert_that(result.periods[0].worked_hours == Fraction(61, 60))
    assert_that(result.periods[0].paid_hours == Fraction(4))


def test_leave_and_weekend_rates_are_inclusive() -> None:
    """Do not pay the ordinary portion twice or cash out accrued time."""
    # Ten 8h days including a single Saturday, Sunday and public holiday.
    days = (28, 29, 30, 31, 33, 34, 36, 37, 38, 39)
    roster = _period(
        *(_shift(day, holiday=day == days[0]) for day in days),
        pattern="full_time_40",
    ).model_copy(update={"starts_on": date(2026, 10, 5)})
    req = _request(roster).model_copy(update={"calendar": _calendar(extra=True)})
    result = price_qas_ordinary(_rates(), req)
    row = result.periods[0]
    assert_that((row.worked_hours, row.paid_hours, row.accrued_hours) == (80, 76, 4))
    assert_that(row.loading_equivalent_hours == 0)
    assert_that(result.ledger.total == _RATE * (76 + 4 + 4 + 8))


def test_holiday_reviews_are_required() -> None:
    """Check district, previous payments and dates."""
    example = _example()
    with pytest.raises(ValueError, match="knowledge"):
        price_qas_ordinary(_release(), example)
    for update, msg in [
        ({"show_district": "no_show_in_window"}, "date and district"),
        ({"show_day_already_paid": True}, "prior show day"),
    ]:
        amended = _calendar().model_copy(update=update)
        with pytest.raises(ValueError, match=msg):
            price_qas_ordinary(
                _rates(),
                example.model_copy(update={"calendar": amended}),
            )
    missed = _request(_period(_shift(4), pattern="part_time"))
    with pytest.raises(ValueError, match="date and district"):
        price_qas_ordinary(
            _rates(),
            missed.model_copy(update={"calendar": _calendar()}),
        )
    elsewhere = missed.model_copy(update={"calendar": _calendar("no_show_in_window")})
    assert_that(price_qas_ordinary(_rates(), elsewhere).ledger.total == _RATE * 8)
    state = example.periods[1].model_copy(update={"engagements": (_shift(28),)})
    with pytest.raises(ValueError, match="reviewed QAS calendar"):
        price_qas_ordinary(_release(), _request(state))


def test_split_and_casual_holiday_fail_closed() -> None:
    """Keep ambiguous minima out of the shared ordinary quote ledger."""
    first = _shift(4, 120, holiday=True)
    later = first.model_copy(
        update={
            "starts_at": first.starts_at + timedelta(hours=4),
            "ends_at": first.ends_at + timedelta(hours=4),
        },
    )
    for period, calendar, msg in [
        (_period(first, later, pattern="part_time"), _calendar(), "Split holiday"),
        (_period(first), _calendar(), "clauses 42 and 51"),
        (_period(first), _calendar(extra=True), "additional clause"),
    ]:
        request = _request(period).model_copy(update={"calendar": calendar})
        with pytest.raises(ValueError, match=msg):
            price_qas_ordinary(_rates(), request)


def _step_release(step: int, amount: int) -> UnitQuoteRelease:
    release = _rates()
    name = release.classification.replace("Increment 1", f"Increment {step}")
    source = release.sources.records[0].model_copy(update={"classifications": (name,)})
    quote = release.quotes[0].model_copy(
        update={
            "amount": Decimal(amount),
            "quote_id": f"fictional-step-{step}",
            "citation": f"Updated Schedule 1, p. 1, September 2026 fortnight, {name}",
        },
    )
    return release.model_copy(
        update={
            "release_id": f"fictional-release-{step}",
            "classification": name,
            "sources": SourceRegistry(records=(source,)),
            "quotes": (quote,),
        },
    )


def _increment() -> QasIncrementRequest:
    holiday_offset = 28  # Second fortnight begins on the statewide holiday.
    before, after = _step_release(5, 3941), _step_release(6, 4031)
    weekdays = (0, 1, 2, 3, 4, 7, 8, 9, 10, 11)
    periods = tuple(
        QasFortnight(
            starts_on=_START + timedelta(days=start),
            pattern="full_time_40",
            engagements=tuple(
                _shift(start + day, holiday=start + day == holiday_offset)
                for day in weekdays
            ),
        )
        for start in (14, holiday_offset)
    )
    return QasIncrementRequest(
        mode="qas_increment",
        roster=_request(*periods).model_copy(
            update={
                "quote_id": before.quotes[0].quote_id,
                "calendar": _calendar(),
            },
        ),
        current_since=date(2025, 10, 5),
        effective_on=date(2026, 10, 5),
        review="manager_certified_continuous_full_time",
        requirements="senior_acp",
        next_release=after,
        next_quote_id=after.quotes[0].quote_id,
    )


def test_increment_prices_holiday_at_new_rate(tmp_path: Path) -> None:
    """Only the second fortnight uses the senior price, including its penalty."""
    request = _increment()
    first = _step_release(5, 3941)
    result = price_qas_increment(first, request)
    assert_that(result.before.ledger.total == Fraction(3941))
    assert_that(result.after.ledger.total == 4031 * Fraction(88, 76))
    assert_that(result.total == 3941 + 4031 * Fraction(88, 76))
    assert_that(result.before.periods[0].ends_on == result.after.periods[0].starts_on)
    assert_that(result.after.periods[0].accrued_hours == Fraction(4))
    raw = request.model_dump_json()
    args, output = inputs(tmp_path, raw, first)
    assert_that(main(args) == 0)
    run = TypeAdapter(QasIncrementRun).validate_json(output.read_bytes())
    assert_that(run.request_sha256 == sha256(raw.encode()).hexdigest())
    assert_that(run.result == result)


def test_increment_requires_reviewed_service_and_one_step(tmp_path: Path) -> None:
    """Reject premature movement, missing senior review and inconsistent releases."""
    request = _increment()
    first = _step_release(5, 3941)
    with pytest.raises(ValueError, match="12 months"):
        price_qas_increment(
            first,
            request.model_copy(update={"current_since": date(2025, 10, 6)}),
        )
    with pytest.raises(ValueError, match="requirements"):
        price_qas_increment(
            first,
            request.model_copy(update={"requirements": "qualified_acp"}),
        )
    skipped = request.model_copy(
        update={
            "next_release": _step_release(7, 4121),
            "next_quote_id": "fictional-step-7",
        },
    )
    with pytest.raises(ValueError, match="next increment"):
        price_qas_increment(first, skipped)
    for change in (
        {"release_id": first.release_id},
        {"as_known_on": date(2026, 12, 18)},
    ):
        other = request.next_release.model_copy(update=change)
        with pytest.raises(ValueError, match="releases"):
            price_qas_increment(
                first,
                request.model_copy(update={"next_release": other}),
            )
    altered = request.model_copy(update={"next_release": _step_release(6, 3941)})
    args, output = inputs(tmp_path, altered.model_dump_json(), first)
    with pytest.raises(SystemExit):
        main(args)
    assert_that(not output.exists())


def test_increment_needs_a_contiguous_full_time_boundary() -> None:
    """A gap, a split period or a change at the first period is out of scope."""
    request = _increment()
    first = _step_release(5, 3941)
    prior, following = request.roster.periods
    for day in (
        prior.starts_on,
        prior.starts_on + timedelta(days=1),
        date(2026, 10, 19),
    ):
        with pytest.raises(ValueError, match="boundary"):
            price_qas_increment(first, request.model_copy(update={"effective_on": day}))
    for change in ({"starts_on": _START}, {"pattern": "part_time"}):
        periods = (prior.model_copy(update=change), following)
        roster = request.roster.model_copy(update={"periods": periods})
        with pytest.raises(ValueError, match="consecutive full-time"):
            price_qas_increment(first, request.model_copy(update={"roster": roster}))
