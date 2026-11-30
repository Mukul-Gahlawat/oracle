"""Allow local browser tests to use an installed Chromium when requested."""
import os
import pytest
from playwright.async_api import BrowserType

@pytest.fixture(autouse=True)
def installed_chromium(monkeypatch):
    executable = os.getenv('TEST_CHROMIUM_EXECUTABLE')
    if not executable:
        return
    launch = BrowserType.launch
    async def local_launch(self, *args, **kwargs):
        if self.name == 'chromium':
            kwargs.setdefault('executable_path', executable)
        return await launch(self, *args, **kwargs)
    monkeypatch.setattr(BrowserType, 'launch', local_launch)
