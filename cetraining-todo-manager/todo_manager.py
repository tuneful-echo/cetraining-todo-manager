#!/usr/bin/env python3
"""
个人待办事项管理器 (Personal Todo List Manager)
==============================================
核心功能：
  - 添加待办事项（内容、优先级、截止日期）
  - 查看待办事项列表（按优先级或截止日期排序）
  - 标记待办事项为已完成
  - 删除已完成的待办事项
扩展功能：
  - 数据持久化（保存到 JSON 文件）
  - 按状态筛选（全部 / 未完成 / 已完成）
  - 逾期提醒
  - 统计信息
  - 导出文本报告
"""
from __future__ import annotations
import json
import os
from datetime import datetime, date
from enum import IntEnum


# =============================================================================
# 数据模型
# =============================================================================
class Priority(IntEnum):
    """优先级枚举（数值越小优先级越高，便于排序）"""
    HIGH = 1
    MEDIUM = 2
    LOW = 3

    @classmethod
    def from_label(cls, label: str):
        """从中文标签转换"""
        mapping = {
            "高": cls.HIGH,
            "中": cls.MEDIUM,
            "低": cls.LOW,
            "1": cls.HIGH,
            "2": cls.MEDIUM,
            "3": cls.LOW,
        }
        return mapping.get(label, cls.MEDIUM)

    def label(self) -> str:
        """返回中文标签"""
        return {Priority.HIGH: "高", Priority.MEDIUM: "中", Priority.LOW: "低"}[self]


class TodoItem:
    """单个待办事项"""
    def __init__(self, content: str, priority: Priority, deadline: str, item_id: int = None):
        self.id = item_id if item_id is not None else id(self)  # 唯一标识
        self.content = content
        self.priority = priority
        self.deadline = deadline  # 格式: YYYY-MM-DD
        self.completed = False
        self.created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def mark_done(self):
        self.completed = True

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "content": self.content,
            "priority": int(self.priority),
            "deadline": self.deadline,
            "completed": self.completed,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "TodoItem":
        item = cls(
            content=data["content"],
            priority=Priority(data["priority"]),
            deadline=data["deadline"],
            item_id=data["id"],
        )
        item.completed = data.get("completed", False)
        item.created_at = data.get("created_at", "")
        return item

    def __repr__(self) -> str:
        status_icon = "[X]" if self.completed else "[ ]"
        return (
            f"{status_icon} ID:{self.id} | {self.deadline} | "
            f"优先级:{self.priority.label()} | {self.content}"
        )


# =============================================================================
# 数据管理
# =============================================================================
class TodoManager:
    """待办事项管理器"""
    DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "todos.json")

    def __init__(self):
        self.items: list[TodoItem] = []
        self._next_id = 1
        self.load()

    # ---- 持久化 ------------------------------------------------------------
    def save(self):
        """保存到 JSON 文件"""
        data = {
            "next_id": self._next_id,
            "items": [item.to_dict() for item in self.items],
        }
        with open(self.DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def load(self):
        """从 JSON 文件加载"""
        if not os.path.exists(self.DATA_FILE):
            return
        try:
            with open(self.DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            self._next_id = data.get("next_id", 1)
            self.items = [TodoItem.from_dict(d) for d in data.get("items", [])]
        except (json.JSONDecodeError, KeyError):
            self.items = []

    # ---- CRUD --------------------------------------------------------------
    def add(self, content: str, priority: Priority, deadline: str):
        """添加待办事项"""
        item = TodoItem(content, priority, deadline, item_id=self._next_id)
        self._next_id += 1
        self.items.append(item)
        self.save()
        print(f"\n  [OK] 已添加: {item.content}")

    def delete(self, item_id: int) -> bool:
        """根据 ID 删除"""
        for i, item in enumerate(self.items):
            if item.id == item_id:
                removed = self.items.pop(i)
                self.save()
                print(f"\n  [DEL] 已删除: {removed.content}")
                return True
        print(f"\n  [ERR] 未找到 ID 为 {item_id} 的事项")
        return False

    def delete_completed(self) -> int:
        """批量删除已完成事项"""
        before = len(self.items)
        self.items = [item for item in self.items if not item.completed]
        after = len(self.items)
        deleted = before - after
        self.save()
        print(f"\n  [DEL] 已删除 {deleted} 条已完成事项")
        return deleted

    def mark_done(self, item_id: int) -> bool:
        """标记为已完成"""
        item = self._find_by_id(item_id)
        if item:
            item.mark_done()
            self.save()
            print(f"\n  [OK] 已完成: {item.content}")
            return True
        print(f"\n  [ERR] 未找到 ID 为 {item_id} 的事项")
        return False

    # ---- 查询 --------------------------------------------------------------
    def _find_by_id(self, item_id: int) -> TodoItem | None:
        for item in self.items:
            if item.id == item_id:
                return item
        return None

    def list_all(self, status_filter: str = "全部", sort_by: str = "优先级"):
        """列出待办事项，支持筛选和排序"""
        # 筛选
        filtered = self._filter(status_filter)
        if not filtered:
            print(f"\n  [空] 没有符合条件的待办事项（筛选: {status_filter}）")
            return
        # 排序
        if sort_by == "优先级":
            filtered.sort(key=lambda x: (int(x.priority), x.deadline))
        elif sort_by == "截止日期":
            filtered.sort(key=lambda x: (x.deadline, int(x.priority)))
        elif sort_by == "ID":
            filtered.sort(key=lambda x: x.id)
        self._print_list(filtered, status_filter, sort_by)

    def _filter(self, status_filter: str) -> list[TodoItem]:
        if status_filter == "已完成":
            return [item for item in self.items if item.completed]
        elif status_filter == "未完成":
            return [item for item in self.items if not item.completed]
        else:  # "全部"
            return list(self.items)

    def _print_list(self, items: list[TodoItem], status_filter: str, sort_by: str):
        """格式化打印列表"""
        total = len(self.items)
        completed_count = sum(1 for item in self.items if item.completed)
        pending_count = total - completed_count

        print(f"\n{'='*66}")
        print(f"  待办事项列表  |  总计: {total}  |  已完成: {completed_count}  |  未完成: {pending_count}")
        print(f"  筛选: {status_filter}  |  排序: {sort_by}")
        print(f"{'='*66}")

        for item in items:
            status_icon = "[OK]" if item.completed else "[ ]"
            # 逾期提醒
            overdue = ""
            if not item.completed:
                try:
                    dl = datetime.strptime(item.deadline, "%Y-%m-%d").date()
                    if dl < date.today():
                        overdue = " [!]已逾期!"
                    elif dl == date.today():
                        overdue = " [!!]今天截止!"
                except ValueError:
                    pass

            priority_display = {Priority.HIGH: "[高]", Priority.MEDIUM: "[中]", Priority.LOW: "[低]"}[item.priority]
            print(f"  {status_icon} #{item.id:<4} {priority_display}  截止: {item.deadline}  {item.content}{overdue}")

        print(f"{'='*66}\n")

    def stats(self):
        """显示统计信息"""
        total = len(self.items)
        completed = sum(1 for i in self.items if i.completed)
        pending = total - completed
        high_priority = sum(1 for i in self.items if i.priority == Priority.HIGH and not i.completed)

        overdue_count = 0
        for i in self.items:
            if not i.completed:
                try:
                    if datetime.strptime(i.deadline, "%Y-%m-%d").date() < date.today():
                        overdue_count += 1
                except ValueError:
                    pass

        print(f"\n{'='*40}")
        print(f"  [统计] 统计信息")
        print(f"  {'-'*38}")
        print(f"  总事项数:    {total}")
        print(f"  已完成:      {completed}")
        print(f"  未完成:      {pending}")
        print(f"  高优先级待办: {high_priority}")
        print(f"  已逾期事项:   {overdue_count}")
        print(f"{'='*40}\n")


# =============================================================================
# 菜单系统
# =============================================================================
class Menu:
    """交互式菜单"""
    def __init__(self, manager: TodoManager):
        self.mgr = manager

    # ---- 输入辅助 ----------------------------------------------------------
    @staticmethod
    def _input_date() -> str:
        """输入日期，支持默认值（今天）"""
        today = date.today().strftime("%Y-%m-%d")
        raw = input(f"  截止日期 (YYYY-MM-DD，回车默认为 {today}): ").strip()
        if not raw:
            return today
        # 简易校验
        try:
            datetime.strptime(raw, "%Y-%m-%d")
            return raw
        except ValueError:
            print(f"  [!] 日期格式错误，已使用默认日期 {today}")
            return today

    @staticmethod
    def _input_priority() -> Priority:
        print("  优先级:  [1] 高  [2] 中  [3] 低")
        raw = input("  请选择 (1-3，回车默认为中): ").strip()
        return Priority.from_label(raw)

    @staticmethod
    def _input_id(prompt: str = "请输入事项 ID") -> int | None:
        raw = input(f"  {prompt}: ").strip()
        try:
            return int(raw)
        except ValueError:
            print("  [!]  请输入有效数字")
            return None

    # ---- 菜单页 ------------------------------------------------------------
    def add_item(self):
        """添加待办事项"""
        print("\n-- 新增待办事项 --")
        content = input("  内容: ").strip()
        if not content:
            print("  [!] 内容不能为空")
            return
        priority = self._input_priority()
        deadline = self._input_date()
        self.mgr.add(content, priority, deadline)

    def view_items(self):
        """查看待办事项"""
        print("\n-- 查看选项 --")
        print("  排序方式:  [1] 按优先级  [2] 按截止日期  [3] 按ID")
        sort_choice = input("  请选择 (回车默认按优先级): ").strip()
        sort_map = {"1": "优先级", "2": "截止日期", "3": "ID"}
        sort_by = sort_map.get(sort_choice, "优先级")

        print("  筛选状态:  [1] 全部  [2] 未完成  [3] 已完成")
        filter_choice = input("  请选择 (回车默认全部): ").strip()
        filter_map = {"1": "全部", "2": "未完成", "3": "已完成"}
        status_filter = filter_map.get(filter_choice, "全部")

        self.mgr.list_all(status_filter=status_filter, sort_by=sort_by)

    def mark_done(self):
        """标记完成"""
        self.mgr.list_all(status_filter="未完成", sort_by="ID")
        item_id = self._input_id("请输入要标记为已完成的事项 ID (直接回车取消)")
        if item_id is not None:
            self.mgr.mark_done(item_id)

    def delete_item(self):
        """删除单个事项"""
        self.mgr.list_all(status_filter="全部", sort_by="ID")
        item_id = self._input_id("请输入要删除的事项 ID (直接回车取消)")
        if item_id is not None:
            self.mgr.delete(item_id)

    def delete_completed(self):
        """批量删除已完成"""
        completed = [i for i in self.mgr.items if i.completed]
        if not completed:
            print("\n  [空] 没有已完成的事项可删除")
            return
        print(f"\n  共有 {len(completed)} 条已完成事项:")
        for item in completed:
            print(f"    [OK] #{item.id}  {item.content}")
        confirm = input("\n  确认全部删除？(y/n): ").strip().lower()
        if confirm == "y":
            self.mgr.delete_completed()

    def run(self):
        """主循环"""
        while True:
            self._show_main_menu()
            choice = input("  请选择操作 (0-7): ").strip()

            if choice == "1":
                self.add_item()
            elif choice == "2":
                self.view_items()
            elif choice == "3":
                self.mark_done()
            elif choice == "4":
                self.delete_item()
            elif choice == "5":
                self.delete_completed()
            elif choice == "6":
                self.mgr.stats()
            elif choice == "7":
                self._export_text()
            elif choice == "0":
                self._exit()
                break
            else:
                print("\n  [!]  无效选择，请重新输入")

            if choice != "0":
                input("\n  按回车继续...")

    def _show_main_menu(self):
        print("\n" + "=" * 46)
        print("    [Todo] 个人待办事项管理器")
        print("=" * 46)
        print("    [1] [+] 添加待办事项")
        print("    [2] [看] 查看待办事项")
        print("    [3] [OK] 标记为已完成")
        print("    [4] [ERR] 删除指定事项")
        print("    [5] [DEL]  批量删除已完成")
        print("    [6] [统计] 查看统计信息")
        print("    [7] [导出] 导出为文本文件")
        print("    [0] [退出] 退出程序")
        print("-" * 46)

    def _exit(self):
        self.mgr.save()
        completed_count = sum(1 for i in self.mgr.items if i.completed)
        pending_count = len(self.mgr.items) - completed_count
        print(f"\n  [再见] 再见！数据已保存。未完成 {pending_count} 项，已完成 {completed_count} 项。\n")

    def _export_text(self):
        """导出为纯文本文件"""
        export_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "todos_export.txt")
        with open(export_path, "w", encoding="utf-8") as f:
            f.write("个人待办事项 - 导出报告\n")
            f.write(f"导出时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 50 + "\n\n")

            # 未完成
            pending = [i for i in self.mgr.items if not i.completed]
            pending.sort(key=lambda x: (int(x.priority), x.deadline))
            f.write(f"【未完成事项】({len(pending)} 项)\n")
            f.write("-" * 40 + "\n")
            for item in pending:
                f.write(f"  #{item.id} [{item.priority.label()}优先级] 截止:{item.deadline}  {item.content}\n")

            # 已完成
            done = [i for i in self.mgr.items if i.completed]
            f.write(f"\n【已完成事项】({len(done)} 项)\n")
            f.write("-" * 40 + "\n")
            for item in done:
                f.write(f"  #{item.id} 截止:{item.deadline}  {item.content}\n")

        print(f"\n  [导出] 已导出到: {export_path}")


# =============================================================================
# 入口
# =============================================================================
def main():
    manager = TodoManager()
    menu = Menu(manager)
    menu.run()


if __name__ == "__main__":
    main()
