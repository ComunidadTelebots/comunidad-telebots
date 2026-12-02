import unittest

from qa_startup_trace import report


def line(pid, tag, message):
    return f'12-02 14:01:02.321 {pid} 900 E {tag}: {message}'


class TraceTest(unittest.TestCase):
    def test_scoped_trace_and_redaction(self):
        lines = [
            line(101, 'AndroidRuntime', 'FATAL EXCEPTION: main'),
            line(101, 'AndroidRuntime', 'Process: org.comunidadtelebots.dev, PID: 101'),
            line(202, 'AndroidRuntime', 'java.lang.IllegalArgumentException: private-account'),
            line(101, 'AndroidRuntime', 'java.lang.IllegalStateException: token=private-value'),
            line(101, 'AndroidRuntime', '\tat org.telegram.messenger.ApplicationLoader.onCreate(ApplicationLoader.java:37)'),
            line(101, 'AndroidRuntime', '\tat java.lang.ClassLoader.loadClass(ClassLoader.java:17)'),
            line(101, 'AndroidRuntime', 'Caused by: java.io.IOException: https://private.test'),
        ]
        self.assertEqual(report(lines), [
            'App fatal exception', 'Exception: java.lang.IllegalStateException',
            'App frame: org.telegram.messenger.ApplicationLoader.onCreate (ApplicationLoader.java:37)',
            'Stack frame: java.lang.ClassLoader.loadClass (ClassLoader.java:17)',
            'Exception: java.io.IOException',
        ])

    def test_redacted_obfuscated_frames_and_phase(self):
        self.assertEqual(report([
            line(17, 'AndroidRuntime', 'FATAL EXCEPTION: main'),
            line(17, 'AndroidRuntime', 'Process: org.comunidadtelebots.dev, PID: 17'),
            line(17, 'AndroidRuntime', 'java.lang.RuntimeException: Unable to get provider com.example.StartupProvider: provider-info-token=secret-value'),
            line(17, 'AndroidRuntime', '    at x.y.a.<init>(SourceFile:42)'),
            line(17, 'AndroidRuntime', '    at android.app.ActivityThread.installProvider(Unknown Source)'),
            line(17, 'AndroidRuntime', '    at x.y.a.a(/private/user/path.java:42)'),
        ]), [
            'App fatal exception', 'Exception: java.lang.RuntimeException',
            'Provider class: com.example.StartupProvider',
            'Failure phase: provider initialization',
            'Stack frame: x.y.a.<init> (SourceFile:42)',
            'Stack frame: android.app.ActivityThread.installProvider (Unknown Source)',
        ])

    def test_unrelated_or_mismatched_pid(self):
        self.assertEqual(report([
            line(12, 'AndroidRuntime', 'FATAL EXCEPTION: main'),
            line(12, 'AndroidRuntime', 'Process: org.comunidadtelebots.dev, PID: 20'),
            line(12, 'AndroidRuntime', 'java.lang.Error: unrelated'),
            line(20, 'AndroidRuntime', 'Process: org.comunidadtelebots.dev, PID: 20'),
            line(20, 'AndroidRuntime', 'java.lang.Error: orphan'),
        ]), [])

    def test_anr_without_live_pid(self):
        self.assertEqual(report([
            line(5, 'am_anr', '[0,88,org.comunidadtelebots.dev,1,private]'),
            line(5, 'am_anr', '[0,89,org.comunidadtelebots.dev.other,1,private]'),
        ]), ['App event: am_anr'])

    def test_crashlytics_build_id_message_is_classified_and_redacted(self):
        self.assertEqual(report([
            line(17, 'AndroidRuntime', 'FATAL EXCEPTION: main'),
            line(17, 'AndroidRuntime', 'Process: org.comunidadtelebots.dev, PID: 17'),
            line(17, 'AndroidRuntime', 'Caused by: java.lang.IllegalStateException: The Crashlytics build ID is missing. private-tail'),
            line(17, 'AndroidRuntime', 'Caused by: java.lang.IllegalArgumentException: The Crashlytics build ID is missing. unrelated'),
        ]), [
            'App fatal exception', 'Exception: java.lang.IllegalStateException',
            'Root cause: Crashlytics build ID missing', 'Exception: java.lang.IllegalArgumentException',
        ])

    def test_child_process(self):
        self.assertEqual(report([
            line(5, 'am_crash', '[0,88,org.comunidadtelebots.dev:push,1,private]'),
        ]), ['App event: am_crash'])


if __name__ == '__main__':
    unittest.main()
