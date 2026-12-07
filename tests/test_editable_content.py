import tempfile
import unittest
from pathlib import Path

from app import database


class EditableContentTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        root = Path(self.temp_dir.name)
        self.old_workspace = database.WORKSPACE
        self.old_db_path = database.DB_PATH
        database.WORKSPACE = root / "workspace"
        database.DB_PATH = database.WORKSPACE / "editorial.db"
        database.init_db()

    def tearDown(self):
        database.WORKSPACE = self.old_workspace
        database.DB_PATH = self.old_db_path
        self.temp_dir.cleanup()

    def test_editable_copy_does_not_overwrite_imported_source(self):
        project_id = database.create_project("Livro", "Autoria")
        original = "CAPÍTULO I\\n\\nTexto original."
        edited = "CAPÍTULO I\\n\\nTexto revisado."
        database.save_source(project_id, original)
        project = database.get_project(project_id)
        self.assertEqual(database.get_project_content(project), original)

        database.save_project_content(project_id, edited)
        project = database.get_project(project_id)
        self.assertEqual(project["source_text"], original)
        self.assertEqual(database.get_project_content(project), edited)

    def test_replacing_imported_file_resets_working_copy(self):
        project_id = database.create_project("Livro")
        database.save_source(project_id, "Primeiro arquivo.")
        database.save_project_content(project_id, "Texto alterado.")
        database.save_source(project_id, "Segundo arquivo.")
        project = database.get_project(project_id)
        self.assertIsNone(project["edited_text"])
        self.assertEqual(database.get_project_content(project), "Segundo arquivo.")

    def test_duplicate_preserves_both_text_versions(self):
        project_id = database.create_project("Livro")
        database.save_source(project_id, "Original.")
        database.save_project_content(project_id, "Editado.")
        duplicate_id = database.duplicate_project(project_id)
        duplicate = database.get_project(duplicate_id)
        self.assertEqual(duplicate["source_text"], "Original.")
        self.assertEqual(database.get_project_content(duplicate), "Editado.")


if __name__ == "__main__":
    unittest.main()
