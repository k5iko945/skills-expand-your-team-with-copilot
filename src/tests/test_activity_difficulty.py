import unittest
from unittest.mock import call, patch

from fastapi import FastAPI

from backend import database
from backend.routers.activities import get_activities, router


class ActivityDifficultyFilterTests(unittest.TestCase):
    def test_level_filter_includes_activities_without_difficulty(self):
        with patch(
            "backend.routers.activities.activities_collection"
        ) as collection:
            collection.find.return_value = []

            self.assertEqual(get_activities(difficulty="Beginner"), {})

        self.assertEqual(
            collection.find.call_args.args[0]["$or"],
            [
                {"difficulty": "Beginner"},
                {"difficulty": {"$exists": False}},
                {"difficulty": None},
                {"difficulty": ""},
            ],
        )

    def test_all_filter_matches_only_unspecified_activities(self):
        with patch(
            "backend.routers.activities.activities_collection"
        ) as collection:
            collection.find.return_value = []

            self.assertEqual(get_activities(difficulty="All"), {})

        self.assertEqual(
            collection.find.call_args.args[0]["$or"],
            [
                {"difficulty": {"$exists": False}},
                {"difficulty": None},
                {"difficulty": ""},
            ],
        )

    def test_difficulty_filter_composes_with_existing_filters(self):
        with patch(
            "backend.routers.activities.activities_collection"
        ) as collection:
            collection.find.return_value = []

            get_activities(day="Monday", difficulty="Advanced")

        query = collection.find.call_args.args[0]
        self.assertEqual(query["schedule_details.days"], {"$in": ["Monday"]})
        self.assertEqual(query["$or"][0], {"difficulty": "Advanced"})

    def test_omitted_difficulty_does_not_add_a_filter(self):
        with patch("backend.routers.activities.activities_collection") as collection:
            collection.find.return_value = []

            get_activities(difficulty=None)

        self.assertEqual(collection.find.call_args.args[0], {})

    def test_api_documents_the_supported_difficulty_values(self):
        app = FastAPI()
        app.include_router(router)
        parameter = next(
            item
            for item in app.openapi()["paths"]["/activities"]["get"]["parameters"]
            if item["name"] == "difficulty"
        )

        self.assertEqual(
            parameter["schema"]["anyOf"][0]["enum"],
            ["Beginner", "Intermediate", "Advanced", "All"],
        )

    def test_existing_sample_activities_get_difficulty_only_when_missing(self):
        with (
            patch.object(database, "activities_collection") as activities,
            patch.object(database, "teachers_collection") as teachers,
        ):
            activities.count_documents.return_value = 1
            teachers.count_documents.return_value = 1

            database.init_database()

        self.assertIn(
            call(
                {"_id": "Programming Class", "difficulty": {"$exists": False}},
                {"$set": {"difficulty": "Beginner"}},
            ),
            activities.update_one.call_args_list,
        )


if __name__ == "__main__":
    unittest.main()
