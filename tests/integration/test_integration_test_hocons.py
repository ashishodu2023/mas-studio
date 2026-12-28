"""Register data-driven fixtures for the local starter networks."""

from unittest import TestCase

import pytest
from neuro_san.test.unittest.dynamic_hocon_unit_tests import DynamicHoconUnitTests
from parameterized import parameterized

from tests.utils.fail_fast_param_mixin import FailFastParamMixin


class TestIntegrationTestHocons(TestCase, FailFastParamMixin):
    """Data-driven cases for the local notes, calculator, and document starters."""

    DYNAMIC = DynamicHoconUnitTests(__file__, path_to_basis="../fixtures")

    @parameterized.expand(
        DynamicHoconUnitTests.from_hocon_list(
            [
                "basic/calculator/add.hocon",
                "basic/documents/list_documents.hocon",
                "basic/notes/list_notes.hocon",
            ]
        ),
        skip_on_empty=True,
    )
    @pytest.mark.integration
    @pytest.mark.integration_basic
    def test_hocon_basic(self, test_name: str, test_hocon: str) -> None:
        """Run one registered local starter fixture.

        :param test_name: The name of a single test.
        :param test_hocon: The hocon file of a single data-driven test case.
        """
        self.DYNAMIC.one_test_hocon(self, test_name, test_hocon)
