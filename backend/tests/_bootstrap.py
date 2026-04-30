"""
文件说明：测试环境引导模块。
作用：为 pytest 测试设置导入路径和公共初始化，保证测试能加载后端应用代码。
"""

from __future__ import annotations  # 导入依赖模块或业务对象，供后续代码使用。

import os  # 导入依赖模块或业务对象，供后续代码使用。
import shutil  # 导入依赖模块或业务对象，供后续代码使用。
import sys  # 导入依赖模块或业务对象，供后续代码使用。
from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。

_PREPARED = False # 设置 _PREPARED，保存后续处理需要使用的值。


def configure_test_env() -> None:  # 定义 configure_test_env 函数，把这段可复用处理逻辑集中封装。
    global _PREPARED # 执行当前语句，完成该位置对应的数据处理或流程控制。

    tests_dir = Path(__file__).resolve().parent # 设置 tests_dir，保存后续处理需要使用的值。
    backend_dir = tests_dir.parent # 设置 backend_dir，保存后续处理需要使用的值。
    backend_dir_str = str(backend_dir) # 设置 backend_dir_str，保存后续处理需要使用的值。
    if backend_dir_str not in sys.path:  # 判断 backend_dir_str not in sys.path，决定是否进入这个处理分支。
        sys.path.insert(0, backend_dir_str) # 调用这行代码对应的处理能力，推进当前业务流程。

    data_dir = backend_dir / "data" # 设置 data_dir，保存后续处理需要使用的值。
    source_db = data_dir / "app.db" # 设置 source_db，保存后续处理需要使用的值。
    test_db = data_dir / "test_app.db" # 设置 test_db，保存后续处理需要使用的值。

    os.environ.setdefault("A3_TESTING", "1") # 调用这行代码对应的处理能力，推进当前业务流程。
    os.environ.setdefault("ADMIN_TOKEN", "unit-test-token") # 调用这行代码对应的处理能力，推进当前业务流程。
    os.environ.setdefault("ADMIN_AUTH_MODE", "dual") # 调用这行代码对应的处理能力，推进当前业务流程。
    os.environ.setdefault("NEWSNOW_BASE_URL", "https://newsnow.busiyi.world") # 调用这行代码对应的处理能力，推进当前业务流程。
    os.environ.setdefault("NEWSNOW_ALLOWED_HOSTS", "newsnow.busiyi.world") # 调用这行代码对应的处理能力，推进当前业务流程。
    os.environ["ENABLE_BACKGROUND_JOBS"] = "false" # 执行当前语句，完成该位置对应的数据处理或流程控制。
    os.environ["DB_PATH"] = str(test_db) # 调用这行代码对应的处理能力，推进当前业务流程。

    if _PREPARED:  # 判断 _PREPARED，决定是否进入这个处理分支。
        return # 返回计算或组装后的结果，交给调用方继续使用。

    data_dir.mkdir(parents=True, exist_ok=True) # 调用这行代码对应的处理能力，推进当前业务流程。
    for suffix in ("", "-wal", "-shm"):  # 遍历数据集合，逐项执行同一套处理逻辑。
        target = Path(f"{test_db}{suffix}") # 设置 target，保存后续处理需要使用的值。
        if target.exists():  # 判断 target.exists()，决定是否进入这个处理分支。
            target.unlink() # 调用这行代码对应的处理能力，推进当前业务流程。

    if source_db.exists():  # 判断 source_db.exists()，决定是否进入这个处理分支。
        shutil.copy2(source_db, test_db) # 调用这行代码对应的处理能力，推进当前业务流程。

    _PREPARED = True # 设置 _PREPARED，保存后续处理需要使用的值。
