"""Unit tests for boundary value case builder."""
from __future__ import annotations
import pytest
from swagger_tester.data.boundary_builder import build_boundary_cases
from swagger_tester.validation.parameter_validator import ParameterConstraint


def _constraint(**kwargs) -> ParameterConstraint:
    defaults = dict(
        name="field", type="integer", required=False,
        minimum=None, maximum=None, exclusive_minimum=False, exclusive_maximum=False,
        min_length=None, max_length=None, pattern=None,
        enum=None, format=None, nullable=False, properties={}, location="body",
    )
    defaults.update(kwargs)
    return ParameterConstraint(**defaults)


class TestNumericalBoundaries:
    def test_minimum_generates_at_and_below(self):
        cases = build_boundary_cases(_constraint(minimum=5))
        labels = [c["label"] for c in cases]
        assert any("at minimum" in l for l in labels)
        assert any("below minimum" in l for l in labels)

    def test_minimum_at_boundary_is_2xx(self):
        cases = build_boundary_cases(_constraint(minimum=5))
        at_min = next(c for c in cases if "at minimum" in c["label"])
        assert at_min["value"] == 5
        assert at_min["expected_status"] == "2xx"

    def test_below_minimum_is_400(self):
        cases = build_boundary_cases(_constraint(minimum=5))
        below = next(c for c in cases if "below minimum" in c["label"])
        assert below["value"] == 4
        assert below["expected_status"] == "400"

    def test_exclusive_minimum_shifts_boundary(self):
        cases = build_boundary_cases(_constraint(minimum=5, exclusive_minimum=True))
        at_min = next(c for c in cases if "at minimum" in c["label"])
        assert at_min["value"] == 6

    def test_maximum_generates_at_and_above(self):
        cases = build_boundary_cases(_constraint(maximum=10))
        labels = [c["label"] for c in cases]
        assert any("at maximum" in l for l in labels)
        assert any("above maximum" in l for l in labels)

    def test_above_maximum_is_400(self):
        cases = build_boundary_cases(_constraint(maximum=10))
        above = next(c for c in cases if "above maximum" in c["label"])
        assert above["value"] == 11
        assert above["expected_status"] == "400"

    def test_zero_is_400_when_minimum_positive(self):
        cases = build_boundary_cases(_constraint(minimum=1))
        # value 0 may appear as "below minimum (0)" due to deduplication
        zero = next(c for c in cases if c["value"] == 0)
        assert zero["expected_status"] == "400"

    def test_zero_is_2xx_when_minimum_zero(self):
        cases = build_boundary_cases(_constraint(minimum=0))
        # value 0 may appear as "at minimum (0)" due to deduplication
        zero = next(c for c in cases if c["value"] == 0)
        assert zero["expected_status"] == "2xx"

    def test_no_cases_when_no_constraints(self):
        cases = build_boundary_cases(_constraint())
        assert cases == []

    def test_deduplication(self):
        # minimum=1, maximum=100 — both generate "zero" and possibly overlapping values
        cases = build_boundary_cases(_constraint(minimum=1, maximum=100))
        values = [str(c["value"]) for c in cases]
        assert len(values) == len(set(values)), "Duplicate values found"


class TestStringBoundaries:
    def test_min_length_at_boundary_is_2xx(self):
        cases = build_boundary_cases(_constraint(type="string", min_length=3))
        at_min = next(c for c in cases if "at minLength" in c["label"])
        assert at_min["value"] == "aaa"
        assert at_min["expected_status"] == "2xx"

    def test_below_min_length_is_400(self):
        cases = build_boundary_cases(_constraint(type="string", min_length=3))
        below = next(c for c in cases if "below minLength" in c["label"])
        assert below["expected_status"] == "400"

    def test_empty_string_is_400_for_nonzero_min_length(self):
        cases = build_boundary_cases(_constraint(type="string", min_length=1))
        # empty string may appear as "below minLength (0)" due to deduplication
        empty = next(c for c in cases if c["value"] == "")
        assert empty["expected_status"] == "400"

    def test_max_length_at_boundary_is_2xx(self):
        cases = build_boundary_cases(_constraint(type="string", max_length=5))
        at_max = next(c for c in cases if "at maxLength" in c["label"])
        assert at_max["value"] == "a" * 5
        assert at_max["expected_status"] == "2xx"

    def test_above_max_length_is_400(self):
        cases = build_boundary_cases(_constraint(type="string", max_length=5))
        above = next(c for c in cases if "above maxLength" in c["label"])
        assert above["value"] == "a" * 6
        assert above["expected_status"] == "400"
