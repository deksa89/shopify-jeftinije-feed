import copy
import unittest
from unittest.mock import patch

from scripts import generate_jeftinije_feed as feed


class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.variant = {
            "id": "gid://shopify/ProductVariant/42",
            "sku": "NEW-42", "barcode": "4006381333931", "price": "30.00",
            "inventoryQuantity": 3,
            "image": {"url": "https://example.com/image.jpg"},
            "product": {
                "status": "ACTIVE", "handle": "new-42",
                "onlineStoreUrl": "https://example.com/products/new-42",
                "title": "New product",
            },
        }

    def test_published_new_product_is_eligible(self):
        self.assertTrue(feed.should_include_variant(self.variant))
        self.assertEqual(feed.product_url(self.variant["product"], "42"),
                         "https://example.com/products/new-42?variant=42")

    def test_active_but_unpublished_is_not_exported_in_any_locale(self):
        self.variant["product"]["onlineStoreUrl"] = None
        for locale in ("", "hr"):
            with self.subTest(locale=locale), patch.object(feed, "FEED_LOCALE", locale):
                self.assertEqual(feed.product_url(self.variant["product"], "42"), "")
                self.assertEqual(feed.exclusion_reason(self.variant), "not_published_online_store")
                self.assertFalse(feed.should_include_variant(self.variant))

    def test_draft_and_out_of_stock_remain_excluded(self):
        draft = copy.deepcopy(self.variant)
        draft["product"]["status"] = "DRAFT"
        self.assertEqual(feed.exclusion_reason(draft), "not_active")
        self.variant["inventoryQuantity"] = 0
        self.assertEqual(feed.exclusion_reason(self.variant), "insufficient_inventory")

    def test_all_new_eligible_variants_are_included(self):
        blocked = copy.deepcopy(self.variant)
        blocked["product"]["onlineStoreUrl"] = None
        unpublished_and_live = [blocked, self.variant]
        with patch.object(feed, "build_item_xml", return_value="<item/>") as build:
            self.assertEqual(feed.build_xml(unpublished_and_live).count("<item/>"), 1)
            build.assert_called_once_with(self.variant)


if __name__ == "__main__":
    unittest.main()
