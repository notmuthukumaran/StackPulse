"""Mocked startup/lifecycle checks. Run using production dependencies."""
import os
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from deployment import web, worker


class DeploymentLaunchTests(unittest.TestCase):
    @patch("deployment.web.time.sleep")
    @patch("deployment.web.stop_processes")
    @patch("deployment.web.StopFlag")
    @patch("deployment.web.subprocess.Popen")
    @patch("deployment.web.subprocess.run")
    def test_web_runs_migration_then_bootstrap_and_bundled_worker(self, run, popen, stop_flag, stop_processes, sleep):
        stop_flag.return_value.requested = False
        proc = MagicMock()
        proc.poll.return_value = 1
        popen.return_value = proc
        with patch.dict(os.environ, {"RUN_MONITOR_WORKER": "true", "PORT": "10000"}):
            self.assertEqual(web.main(), 1)
        self.assertEqual(run.call_args_list[0].args[0][1:], ["manage.py", "migrate", "--noinput"])
        self.assertEqual(run.call_args_list[1].args[0][1:], ["manage.py", "bootstrap_operator"])
        self.assertEqual(popen.call_count, 2)
        self.assertIn("config.wsgi:application", popen.call_args_list[0].args[0])
        self.assertEqual(popen.call_args_list[1].args[0][1:], ["-m", "deployment.worker"])
        stop_processes.assert_called_once()

    @patch("deployment.worker.time.sleep")
    @patch("deployment.worker.stop_processes")
    @patch("deployment.worker.StopFlag")
    @patch("deployment.worker.subprocess.Popen")
    @patch("deployment.worker.psycopg.connect")
    @patch("django.setup")
    def test_worker_waits_for_lock_before_starting_monitor(self, setup, connect, popen, stop_flag, stop_processes, sleep):
        stop_flag.return_value.requested = False
        conn = connect.return_value.__enter__.return_value
        conn.execute.return_value.fetchone.side_effect = [(False,), (True,)]
        proc = popen.return_value
        proc.poll.return_value = 1
        with patch.dict(os.environ, {"DATABASE_URL": "postgresql://dummy:dummy@localhost/test"}), patch(
            "django.conf.settings", SimpleNamespace(DATABASES={"default": {"OPTIONS": {"sslmode": "require"}}})
        ):
            self.assertEqual(worker.main(), 1)
        self.assertEqual(conn.execute.call_count, 2)
        self.assertIn("pg_try_advisory_lock", conn.execute.call_args_list[0].args[0])
        self.assertEqual(popen.call_count, 1)
        self.assertEqual(popen.call_args.args[0][1:], ["manage.py", "monitor_worker"])
        stop_processes.assert_called_once()


if __name__ == "__main__":
    unittest.main()
