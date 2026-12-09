import importlib.util
import os
from types import ModuleType
from unittest import mock

from django.contrib.staticfiles.storage import StaticFilesStorage
from django.core.files.storage import FileSystemStorage, storages
from django.test import TestCase, override_settings

from styleguide_example.files.models import File

S3_ENVIRONMENT = {
    "FILE_UPLOAD_STORAGE": "s3",
    "AWS_S3_ACCESS_KEY_ID": "test-access-key-id",
    "AWS_S3_SECRET_ACCESS_KEY": "test-secret-access-key",
    "AWS_STORAGE_BUCKET_NAME": "test-bucket",
    "AWS_S3_REGION_NAME": "eu-central-1",
}


def load_files_and_storages_settings(**environment) -> ModuleType:
    """
    `config.settings.files_and_storages` reads the environment at import time.

    We execute a fresh copy of it with the given environment,
    without touching the already loaded settings.
    """
    spec = importlib.util.find_spec("config.settings.files_and_storages")
    assert spec is not None and spec.loader is not None

    module = importlib.util.module_from_spec(spec)

    with mock.patch.dict(os.environ, environment):
        spec.loader.exec_module(module)

    return module


def settings_from_module(module: ModuleType) -> dict:
    return {name: getattr(module, name) for name in dir(module) if name.isupper()}


class FileStoragesTests(TestCase):
    def test_s3_upload_storage_uses_s3_as_default_storage(self):
        s3_settings = settings_from_module(load_files_and_storages_settings(**S3_ENVIRONMENT))

        with override_settings(**s3_settings):
            self.assertEqual(type(storages["default"]).__name__, "S3Storage")

            file = File(file="files/example.txt")

            self.assertTrue(file.url.startswith("https://test-bucket.s3.amazonaws.com/files/example.txt"))

    def test_s3_upload_storage_keeps_static_files_storage(self):
        s3_settings = settings_from_module(load_files_and_storages_settings(**S3_ENVIRONMENT))

        with override_settings(**s3_settings):
            self.assertIsInstance(storages["staticfiles"], StaticFilesStorage)

    def test_local_upload_storage_uses_file_system_storage(self):
        local_settings = settings_from_module(load_files_and_storages_settings(FILE_UPLOAD_STORAGE="local"))

        self.assertNotIn("STORAGES", local_settings)

        with override_settings(**local_settings):
            self.assertIsInstance(storages["default"], FileSystemStorage)

            file = File(file="files/example.txt")

            self.assertEqual(file.url, "http://localhost:8000/media/files/example.txt")
