import os
import sys
import unittest
from unittest.mock import MagicMock

sys.path.insert(0, os.getcwd())

from instaloader import Instaloader
from instaloader.exceptions import BadResponseException
from instaloader.structures import Profile

DOC_ID = "29454843627466162"
FRIENDLY_NAME = "PolarisProfileReelsTabContentQuery"
FIRST_PAGE_VARIABLES = {
    "data": {"include_feed_video": True, "page_size": 12, "target_user_id": "12345"},
    "user_id": "12345",
    "__relay_internal__pv__PolarisProductTagIndicatorEnabledrelayprovider": False,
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

    def test_later_pages_send_the_cursor(self):
        self.loader.get_reels_page(12345, after="cursor")

        self.assertEqual(
            self.query.call_args.args[1],
            {**FIRST_PAGE_VARIABLES, "after": "cursor", "before": None, "first": 12, "last": None},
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


class TestProfileReels(unittest.TestCase):
    def test_get_reels_sends_the_same_query(self):
        context = MagicMock()
        context.doc_id_graphql_query.return_value = reels_response({"edges": [], "page_info": {}})
        profile = Profile(context, {"id": 12345, "username": "natgeo"})
        profile._has_full_metadata = True

        self.assertEqual(list(profile.get_reels()), [])

        context.doc_id_graphql_query.assert_called_once_with(
            DOC_ID, FIRST_PAGE_VARIABLES, "https://www.instagram.com/natgeo/", friendly_name=FRIENDLY_NAME
        )


if __name__ == "__main__":
    unittest.main()
