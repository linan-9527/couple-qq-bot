"""
定时消息插件

支持 cron 表达式定时向指定用户或群聊发送消息。
所有定时任务持久化到 JSON 文件。
"""

import json
import uuid
import random
from datetime import datetime, timedelta
from pathlib import Path
from dataclasses import dataclass, field, asdict

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.date import DateTrigger
from apscheduler.jobstores.base import JobLookupError
from loguru import logger

from nonebot import get_bot, get_driver
from nonebot import on_command
from nonebot.adapters.onebot.v11 import Bot, MessageEvent
from nonebot.permission import SUPERUSER

from ..config import SCHEDULE_PATH, ADMIN_QQ, DEBUG


# --- 数据模型 ---
@dataclass
class ScheduledTask:
    """定时任务"""
    id: str
    name: str
    cron: str
    target_type: str               # "user" | "group"
    target_id: str
    message: str
    enabled: bool = True
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    last_sent: str | None = None


class ScheduleManager:
    """定时任务管理器"""

    def __init__(self, path: Path = SCHEDULE_PATH):
        self.path = path
        self._tasks: dict[str, ScheduledTask] = {}
        self._scheduler = AsyncIOScheduler()
        self._load()

    def _load(self):
        """从文件加载定时任务"""
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
                for item in data:
                    task = ScheduledTask(**item)
                    self._tasks[task.id] = task
                    if task.enabled:
                        self._add_job(task)
                logger.info(f"⏰ 加载了 {len(self._tasks)} 个定时任务")
            except Exception as e:
                logger.error(f"加载定时任务失败: {e}")
                self._tasks = {}
        else:
            self._tasks = {}

    def _save(self):
        """保存定时任务到文件"""
        data = [asdict(task) for task in self._tasks.values()]
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def _add_job(self, task: ScheduledTask):
        """向 APScheduler 添加任务"""
        try:
            self._scheduler.add_job(
                func=self._execute_task,
                trigger=CronTrigger.from_crontab(task.cron),
                args=[task.id],
                id=task.id,
                name=task.name,
                replace_existing=True,
            )
            logger.debug(f"  ⏰ 添加定时: {task.name} ({task.cron})")
        except Exception as e:
            logger.error(f"添加定时任务失败 [{task.id}]: {e}")

    async def _execute_task(self, task_id: str):
        """执行定时任务 — 发送消息"""
        task = self._tasks.get(task_id)
        if not task or not task.enabled:
            return

        try:
            bot: Bot = get_bot()

            if task.target_type == "user":
                await bot.send_private_msg(
                    user_id=int(task.target_id),
                    message=task.message,
                )
            elif task.target_type == "group":
                await bot.send_group_msg(
                    group_id=int(task.target_id),
                    message=task.message,
                )

            task.last_sent = datetime.now().isoformat()
            self._save()
            logger.info(f"⏰ 定时发送: {task.name} -> {task.target_type}:{task.target_id}")

        except Exception as e:
            logger.error(f"定时任务执行失败 [{task_id}]: {e}")

    def add(
        self, name: str, cron: str, target_type: str,
        target_id: str, message: str, enabled: bool = True,
    ) -> ScheduledTask:
        """添加定时任务"""
        task = ScheduledTask(
            id=uuid.uuid4().hex[:8],
            name=name,
            cron=cron,
            target_type=target_type,
            target_id=target_id,
            message=message,
            enabled=enabled,
        )
        self._tasks[task.id] = task
        self._save()
        if enabled:
            self._add_job(task)
        logger.info(f"✅ 添加定时任务: {task.name} [{task.id}]")
        return task

    def remove(self, task_id: str) -> bool:
        """删除定时任务"""
        task = self._tasks.pop(task_id, None)
        if task is None:
            return False
        try:
            self._scheduler.remove_job(task_id)
        except JobLookupError:
            pass
        self._save()
        logger.info(f"🗑️ 删除定时任务: {task.name} [{task_id}]")
        return True

    def toggle(self, task_id: str, enabled: bool) -> bool:
        """启用/禁用定时任务"""
        task = self._tasks.get(task_id)
        if task is None:
            return False
        task.enabled = enabled
        if enabled:
            self._add_job(task)
        else:
            try:
                self._scheduler.remove_job(task_id)
            except JobLookupError:
                pass
        self._save()
        logger.info(f"🔄 {'启用' if enabled else '禁用'}定时任务: {task.name} [{task_id}]")
        return True

    def list_all(self) -> list[ScheduledTask]:
        """列出所有任务"""
        return list(self._tasks.values())

    def add_random_daily(
        self, name: str, start_h: int, start_m: int,
        end_h: int, end_m: int,
        target_type: str, target_id: str, message: str,
    ):
        """添加每天随机时间的任务"""
        job_id = f"random_{name}"

        async def _random_wrapper():
            task = self._tasks.get(job_id)
            if not task or not task.enabled:
                return
            try:
                bot: Bot = get_bot()
                if task.target_type == "user":
                    await bot.send_private_msg(user_id=int(task.target_id), message=task.message)
                elif task.target_type == "group":
                    await bot.send_group_msg(group_id=int(task.target_id), message=task.message)
                task.last_sent = datetime.now().isoformat()
                logger.info(f"🎲 随机发送: {task.name} -> {task.target_type}:{task.target_id}")
            except Exception as e:
                logger.error(f"随机发送失败 [{job_id}]: {e}")
            finally:
                # 安排明天的随机时间
                self._schedule_next_random(job_id, start_h, start_m, end_h, end_m)

        # 创建或更新任务记录
        if job_id not in self._tasks:
            task = ScheduledTask(
                id=job_id, name=name,
                cron=f"random {start_h}:{start_m}-{end_h}:{end_m}",
                target_type=target_type, target_id=target_id, message=message,
            )
            self._tasks[job_id] = task
            self._save()

        # 替换调度函数
        self._scheduler.add_job(
            func=_random_wrapper, trigger=DateTrigger(
                run_date=self._random_time_today(start_h, start_m, end_h, end_m)
            ),
            id=job_id, name=name, replace_existing=True,
        )
        logger.info(f"🎲 随机定时: {name} ({start_h}:{start_m}-{end_h}:{end_m})")

    def _random_time_today(self, start_h: int, start_m: int, end_h: int, end_m: int) -> datetime:
        """计算今天范围内的随机时间，如果已过则算明天"""
        now = datetime.now()
        start = now.replace(hour=start_h, minute=start_m, second=0, microsecond=0)
        end = now.replace(hour=end_h, minute=end_m, second=0, microsecond=0)
        if end <= start:
            end += timedelta(days=1)
        # 随机秒数
        total_seconds = (end - start).total_seconds()
        random_seconds = random.randint(0, int(total_seconds))
        target = start + timedelta(seconds=random_seconds)
        if target < now:
            target += timedelta(days=1)
        return target

    def _schedule_next_random(self, job_id: str, start_h: int, start_m: int, end_h: int, end_m: int):
        """安排下一次随机时间"""
        job = self._scheduler.get_job(job_id)
        if not job:
            return
        next_time = self._random_time_today(start_h, start_m, end_h, end_m)
        self._scheduler.add_job(
            func=job.func,
            trigger=DateTrigger(run_date=next_time),
            id=job_id, replace_existing=True,
        )

    def start(self):
        """启动调度器"""
        if self._scheduler.running:
            return
        self._scheduler.start()
        logger.info("⏰ 定时任务调度器已启动")

    def shutdown(self):
        """停止调度器"""
        if self._scheduler.running:
            self._scheduler.shutdown(wait=False)


# 全局单例
_schedule_manager: ScheduleManager | None = None


def get_schedule_manager() -> ScheduleManager:
    global _schedule_manager
    if _schedule_manager is None:
        _schedule_manager = ScheduleManager()
    return _schedule_manager


# --- 启动和关闭事件 ---
driver = get_driver()


@driver.on_startup
async def start_scheduler():
    manager = get_schedule_manager()
    manager.start()

    # 默认早安晚安随机定时（仅当管理员配置了时）
    if ADMIN_QQ:
        admin_qq = ADMIN_QQ[0]
        # 早安: 每天 7:00-9:00 随机
        manager.add_random_daily(
            name="早安", start_h=7, start_m=0, end_h=9, end_m=0,
            target_type="user", target_id=admin_qq,
            message="早安喵！今天也要开心鸭 [CQ:face,id=21]",
        )
        # 晚安: 每天 23:30-2:00 随机
        manager.add_random_daily(
            name="晚安", start_h=23, start_m=30, end_h=2, end_m=0,
            target_type="user", target_id=admin_qq,
            message="晚晚安安喵~ 早点休息 [CQ:face,id=13]",
        )


@driver.on_shutdown
async def shutdown_scheduler():
    get_schedule_manager().shutdown()


# --- 定时管理命令 ---
list_cmd = on_command("前任 定时列表", aliases={"bot 定时列表"}, priority=5, block=True)


@list_cmd.handle()
async def list_schedules(bot: Bot, event: MessageEvent):
    """列出所有定时任务"""
    # 非管理员只能看到数量
    manager = get_schedule_manager()
    tasks = manager.list_all()

    if str(event.user_id) not in ADMIN_QQ:
        await bot.send(event, f"📋 当前有 {len(tasks)} 个定时任务在运行~")
        return

    if not tasks:
        await bot.send(event, "📋 当前没有定时任务。")
        return

    lines = ["📋 **定时任务列表**\n"]
    for t in tasks:
        status = "✅" if t.enabled else "❌"
        target = f"{'私聊' if t.target_type == 'user' else '群聊'}:{t.target_id}"
        lines.append(
            f"{status} [{t.id}] {t.name}\n"
            f"    Cron: `{t.cron}`\n"
            f"    目标: {target}\n"
            f"    消息: {t.message[:50]}{'...' if len(t.message) > 50 else ''}"
        )
        if t.last_sent:
            lines.append(f"    上次发送: {t.last_sent[:16]}")
        lines.append("")

    await bot.send(event, "\n".join(lines))
