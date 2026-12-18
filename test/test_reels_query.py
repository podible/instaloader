import os
import sys
import unittest
from unittest.mock import MagicMock

sys.path.insert(0, os.getcwd())

from instaloader import Instaloader
from instaloader.exceptions import BadResponseException

DOC_ID = "29591637413831202"
FRIENDLY_NAME = "PolarisProfileReelsTabContentQuery"
FIRST_PAGE_VARIABLES = {
    "data": {"include_feed_video": True, "page_size": 12, "target_user_id": "12345"},
    "user_id": "12345",
    "__relay_internal__pv__PolarisProductTagIndicatorEnabledrelayprovider": False,
    "__relay_internal__pv__PolarisFeaturesViewCountEnabledrelayprovider": True,
    "__relay_internal__pv__PolarisShortDramaEnabledrelayprovider": True,
}
CONNECTION = {
    "edges": [{"node": {"media": {"pk": "1", "code": "abc"}}}],
    "page_info": {"end_cursor": "next", "has_next_page": True},
}


def reels_response(connection):
    return {"data": {"fetch__XDTUserDict": {"clips_connection": connection, "id": "12345"}}, "status": "ok"}


class TestReelsPage(unittest.TestCase):
    def setUp(self):
        self.loader = Instaloader(iphone_support=False, quiet=True)
        self.loader.context = MagicMock()
        self.query = self.loader.context.doc_id_graphql_query
        self.query.return_value = reels_response(CONNECTION)

    def test_first_page_sends_the_web_app_query(self):
        self.assertEqual(self.loader.get_reels_page(12345), CONNECTION)

        self.query.assert_called_once_with(DOC_ID, FIRST_PAGE_VARIABLES, friendly_name=FRIENDLY_NAME)

    def test_later_pages_send_the_web_app_connection_query(self):
        self.assertEqual(self.loader.get_reels_page(12345, after="cursor"), CONNECTION)

        self.query.assert_called_once_with(
            "30449546781305106",
            {
                "after": "cursor",
                "data": FIRST_PAGE_VARIABLES["data"],
                "first": 6,
                "showProductTagBadge": False,
                "id": "12345",
                **{k: v for k, v in FIRST_PAGE_VARIABLES.items() if k.startswith("__relay_internal__")},
            },
            friendly_name="PolarisProfileReelsTabContentQuery_connection",
        )

    def test_response_without_clips_connection_edges_raises(self):
        for response in (
            {"data": None, "status": "ok"},
            {"data": {"fetch__XDTUserDict": None}, "status": "ok"},
            reels_response(None),
            reels_response({"page_info": {}}),
            {"data": {"xdt_api__v1__clips__user__connection_v2": {"edges": []}}, "status": "ok"},
        ):
            with self.subTest(response=response):
                self.query.return_value = response
                with self.assertRaisesRegex(BadResponseException, "no fetch__XDTUserDict.clips_connection edges"):
                    self.loader.get_reels_page(12345)


if __name__ == "__main__":
    unittest.main()
