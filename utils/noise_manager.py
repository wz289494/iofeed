"""
噪音数据管理工具
负责在本地记录噪音数据的ID，并提供读取与更新能力

功能需求：
- 将噪音数据的id记录到 config/noise/twitter_noise.txt 中
- 每次噪音识别之前，可以从该文件中读取历史噪音ID进行核对
- 噪音ID记录只保留最近7天的数据，超过7天后进行覆盖更新
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Iterable, Set

from utils.logger import get_logger


logger = get_logger("noise_manager")

# 存储设置
NOISE_FILE_PATH = Path(__file__).parent.parent / "config" / "noise" / "twitter_noise.txt"
YOUTUBE_NOISE_FILE_PATH = Path(__file__).parent.parent / "config" / "noise" / "youtube_noise.txt"
ARXIV_NOISE_FILE_PATH = Path(__file__).parent.parent / "config" / "noise" / "arxiv_noise.txt"
NOISE_RETENTION_DAYS = 7
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

@dataclass
class NoiseData:
    """噪音数据结构，包含最近一次更新时间和噪音ID集合"""

    last_update: datetime
    ids: Set[int]


def _read_noise_file(file_path: Path = NOISE_FILE_PATH) -> NoiseData | None:
    """
    从噪音文件中读取数据

    文件格式约定：
    - 第一行：最近更新时间，格式为 DATE_FORMAT
    - 后续每行：一个整数ID

    Returns:
        NoiseData | None: 解析成功返回NoiseData，解析失败或文件不存在时返回None
    """
    if not file_path.exists():
        return None

    try:
        with file_path.open("r", encoding="utf-8") as f:
            lines = [line.strip() for line in f.readlines() if line.strip()]

        if not lines:
            return None

        # 第一行是时间戳
        try:
            last_update = datetime.strptime(lines[0], DATE_FORMAT)
        except ValueError as exc:
            logger.warning(f"{file_path.name} 时间戳解析失败，将视为无效文件: {exc}")
            return None

        # 其余行是ID
        ids: Set[int] = set()
        for line in lines[1:]:
            try:
                ids.add(int(line))
            except ValueError:
                logger.warning(f"{file_path.name} 中存在无法解析为int的ID: {line}")
                continue

        return NoiseData(last_update=last_update, ids=ids)
    except OSError as exc:
        logger.warning(f"读取 {file_path.name} 失败: {exc}")
        return None


def _write_noise_file(noise_data: NoiseData, file_path: Path = NOISE_FILE_PATH) -> None:
    """
    将噪音数据写入文件（覆盖写入）

    Args:
        noise_data: 噪音数据对象
        file_path: 噪音文件路径，默认为 Twitter 噪音文件
    """
    try:
        file_path.parent.mkdir(parents=True, exist_ok=True)
        with file_path.open("w", encoding="utf-8") as f:
            # 第一行写入更新时间
            f.write(noise_data.last_update.strftime(DATE_FORMAT) + "\n")
            # 其余行写入ID
            for noise_id in sorted(noise_data.ids):
                f.write(f"{noise_id}\n")
    except OSError as exc:
        logger.warning(f"写入 {file_path.name} 失败: {exc}")


def load_noise_ids() -> Set[int]:
    """
    加载当前有效的Twitter噪音ID集合

    - 如果文件不存在或格式无效，返回空集合
    - 如果距离上次更新时间超过 NOISE_RETENTION_DAYS，则视为过期，返回空集合

    Returns:
        Set[int]: 当前有效的噪音ID集合
    """
    noise_data = _read_noise_file(NOISE_FILE_PATH)
    if not noise_data:
        return set()

    now = datetime.now()
    if now - noise_data.last_update > timedelta(days=NOISE_RETENTION_DAYS):
        logger.info("噪音ID文件已超过保留期，将在下次更新时覆盖重建")
        return set()

    return set(noise_data.ids)


def update_noise_ids(new_noise_ids: Iterable[int]) -> None:
    """
    使用新的Twitter噪音ID集合更新本地记录

    规则：
    - 如果现有文件不存在或已过保留期：直接以 new_noise_ids 重建文件
    - 否则：在原有ID基础上合并新ID，更新时间为当前时间

    Args:
        new_noise_ids: 本次识别得到的噪音ID迭代器
    """
    new_ids_set: Set[int] = {int(i) for i in new_noise_ids if i is not None}
    if not new_ids_set:
        # 本次没有新增噪音，无需写入
        return

    existing = _read_noise_file(NOISE_FILE_PATH)
    now = datetime.now()

    if existing is None or now - existing.last_update > timedelta(days=NOISE_RETENTION_DAYS):
        # 直接覆盖重建
        noise_data = NoiseData(last_update=now, ids=new_ids_set)
    else:
        # 合并旧ID与新ID
        merged_ids = set(existing.ids)
        merged_ids.update(new_ids_set)
        noise_data = NoiseData(last_update=now, ids=merged_ids)

    _write_noise_file(noise_data, NOISE_FILE_PATH)


def load_youtube_noise_ids() -> Set[int]:
    """
    加载当前有效的YouTube噪音ID集合

    - 如果文件不存在或格式无效，返回空集合
    - 如果距离上次更新时间超过 NOISE_RETENTION_DAYS，则视为过期，返回空集合

    Returns:
        Set[int]: 当前有效的噪音ID集合
    """
    noise_data = _read_noise_file(YOUTUBE_NOISE_FILE_PATH)
    if not noise_data:
        return set()

    now = datetime.now()
    if now - noise_data.last_update > timedelta(days=NOISE_RETENTION_DAYS):
        logger.info("YouTube噪音ID文件已超过保留期，将在下次更新时覆盖重建")
        return set()

    return set(noise_data.ids)


def update_youtube_noise_ids(new_noise_ids: Iterable[int]) -> None:
    """
    使用新的YouTube噪音ID集合更新本地记录

    规则：
    - 如果现有文件不存在或已过保留期：直接以 new_noise_ids 重建文件
    - 否则：在原有ID基础上合并新ID，更新时间为当前时间

    Args:
        new_noise_ids: 本次识别得到的噪音ID迭代器
    """
    new_ids_set: Set[int] = {int(i) for i in new_noise_ids if i is not None}
    if not new_ids_set:
        # 本次没有新增噪音，无需写入
        return

    existing = _read_noise_file(YOUTUBE_NOISE_FILE_PATH)
    now = datetime.now()

    if existing is None or now - existing.last_update > timedelta(days=NOISE_RETENTION_DAYS):
        # 直接覆盖重建
        noise_data = NoiseData(last_update=now, ids=new_ids_set)
    else:
        # 合并旧ID与新ID
        merged_ids = set(existing.ids)
        merged_ids.update(new_ids_set)
        noise_data = NoiseData(last_update=now, ids=merged_ids)

    _write_noise_file(noise_data, YOUTUBE_NOISE_FILE_PATH)


def load_arxiv_noise_ids() -> Set[int]:
    """
    加载当前有效的arXiv噪音ID集合

    - 如果文件不存在或格式无效，返回空集合
    - 如果距离上次更新时间超过 NOISE_RETENTION_DAYS，则视为过期，返回空集合

    Returns:
        Set[int]: 当前有效的噪音ID集合
    """
    noise_data = _read_noise_file(ARXIV_NOISE_FILE_PATH)
    if not noise_data:
        return set()

    now = datetime.now()
    if now - noise_data.last_update > timedelta(days=NOISE_RETENTION_DAYS):
        logger.info("arXiv噪音ID文件已超过保留期，将在下次更新时覆盖重建")
        return set()

    return set(noise_data.ids)


def update_arxiv_noise_ids(new_noise_ids: Iterable[int]) -> None:
    """
    使用新的arXiv噪音ID集合更新本地记录

    规则：
    - 如果现有文件不存在或已过保留期：直接以 new_noise_ids 重建文件
    - 否则：在原有ID基础上合并新ID，更新时间为当前时间

    Args:
        new_noise_ids: 本次识别得到的噪音ID迭代器
    """
    new_ids_set: Set[int] = {int(i) for i in new_noise_ids if i is not None}
    if not new_ids_set:
        # 本次没有新增噪音，无需写入
        return

    existing = _read_noise_file(ARXIV_NOISE_FILE_PATH)
    now = datetime.now()

    if existing is None or now - existing.last_update > timedelta(days=NOISE_RETENTION_DAYS):
        # 直接覆盖重建
        noise_data = NoiseData(last_update=now, ids=new_ids_set)
    else:
        # 合并旧ID与新ID
        merged_ids = set(existing.ids)
        merged_ids.update(new_ids_set)
        noise_data = NoiseData(last_update=now, ids=merged_ids)

    _write_noise_file(noise_data, ARXIV_NOISE_FILE_PATH)

