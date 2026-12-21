"""推送目标的多平台抽象：Alconna Target 序列化 + 旧 SAA 目标迁移

仓库没有引入 pytest，这个文件可以直接跑：

    .venv\Scripts\python.exe tests/test_push_target.py
"""

import os
import tempfile
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix='dialectlist-target-'))
os.environ['SQLALCHEMY_DATABASE_URL'] = (
	f'sqlite+aiosqlite:///{_TMP / "test.sqlite3"}'
)
os.environ['ALEMBIC_STARTUP_CHECK'] = 'false'
os.environ.setdefault('RENDER__PROVIDER', 'playwright')

import nonebot  # noqa: E402

nonebot.init(driver='~none')
for _plugin in (
	'nonebot_plugin_orm',
	'nonebot_plugin_uninfo',
	'nonebot_plugin_chatrecorder',
	'nonebot_plugin_htmlrender',
	'nonebot_plugin_dialectlist',
):
	nonebot.load_plugin(_plugin)

from nonebot_plugin_alconna import Target  # noqa: E402
from nonebot_plugin_alconna.uniseg.constraint import SupportScope  # noqa: E402

from nonebot_plugin_dialectlist.push import (  # noqa: E402
	_resolve_target,
	_target_from_payload,
)


def test_qq_falls_back_without_stored_target() -> None:
	# 没有存目标的 QQ 群还是按老路子走
	target = _resolve_target('999999999999999999')
	assert isinstance(target, Target)
	assert target.id == '999999999999999999'
	assert target.private is False
	print('qq fallback ok')


def test_non_numeric_without_target() -> None:
	assert _resolve_target('not-a-number') is None
	print('non-numeric skip ok')


def test_target_roundtrip() -> None:
	original = Target.group('123456', scope=SupportScope.qq_client)
	payload = original.dump()
	assert isinstance(payload, dict)
	assert Target.load(dict(payload)) == original
	print('target roundtrip ok')


def test_legacy_saa_qq_target() -> None:
	payload = {'platform_type': 'QQ Group', 'group_id': 123456}
	target = _target_from_payload(payload)
	assert isinstance(target, Target)
	assert target.id == '123456'
	assert target.private is False
	print('legacy SAA QQ group target ok')


def test_legacy_saa_other_platform_not_silently_converted() -> None:
	payload = {'platform_type': 'Telegram Common', 'chat_id': -1001234567890}
	assert _target_from_payload(payload) is None
	print('legacy non-QQ target skipped ok')


if __name__ == '__main__':
	test_qq_falls_back_without_stored_target()
	test_non_numeric_without_target()
	test_target_roundtrip()
	test_legacy_saa_qq_target()
	test_legacy_saa_other_platform_not_silently_converted()
	print('all push target tests passed')
