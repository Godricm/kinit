#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : datetime_tool.py
# @IDE            : PyCharm
# @desc           : 日期时间工具

from datetime import datetime, timedelta
from typing import List, Optional
import pytz

from ..base import BaseTool, ToolParameter, ToolParameterType, ToolResult


class DateTimeTool(BaseTool):
    """
    日期时间工具
    
    获取当前时间、日期计算、时区转换等
    """
    
    @property
    def name(self) -> str:
        return "datetime"
    
    @property
    def label(self) -> str:
        return "日期时间"
    
    @property
    def description(self) -> str:
        return """获取日期时间信息或进行日期计算。支持以下操作：
- now: 获取当前日期时间
- date: 获取当前日期
- time: 获取当前时间
- add: 日期加减计算（需指定 days/hours/minutes 参数）
- diff: 计算两个日期的差值
- format: 格式化日期（需指定 date_string 和 format 参数）
- timezone: 时区转换"""
    
    @property
    def category(self) -> str:
        return "utility"
    
    @property
    def parameters(self) -> List[ToolParameter]:
        return [
            ToolParameter(
                name="operation",
                type=ToolParameterType.STRING,
                description="操作类型：now/date/time/add/diff/format/timezone",
                required=True,
                enum=["now", "date", "time", "add", "diff", "format", "timezone"]
            ),
            ToolParameter(
                name="timezone",
                type=ToolParameterType.STRING,
                description="时区，如 'Asia/Shanghai'、'UTC'、'America/New_York'",
                required=False,
                default="Asia/Shanghai"
            ),
            ToolParameter(
                name="days",
                type=ToolParameterType.INTEGER,
                description="要加减的天数（用于 add 操作）",
                required=False,
                default=0
            ),
            ToolParameter(
                name="hours",
                type=ToolParameterType.INTEGER,
                description="要加减的小时数（用于 add 操作）",
                required=False,
                default=0
            ),
            ToolParameter(
                name="minutes",
                type=ToolParameterType.INTEGER,
                description="要加减的分钟数（用于 add 操作）",
                required=False,
                default=0
            ),
            ToolParameter(
                name="date_string",
                type=ToolParameterType.STRING,
                description="日期字符串（用于 format/diff 操作）",
                required=False
            ),
            ToolParameter(
                name="date_string_2",
                type=ToolParameterType.STRING,
                description="第二个日期字符串（用于 diff 操作）",
                required=False
            ),
            ToolParameter(
                name="format",
                type=ToolParameterType.STRING,
                description="日期格式，如 '%Y-%m-%d %H:%M:%S'",
                required=False,
                default="%Y-%m-%d %H:%M:%S"
            ),
        ]
    
    async def execute(
        self,
        operation: str,
        timezone: str = "Asia/Shanghai",
        days: int = 0,
        hours: int = 0,
        minutes: int = 0,
        date_string: str = None,
        date_string_2: str = None,
        format: str = "%Y-%m-%d %H:%M:%S",
        **kwargs
    ) -> ToolResult:
        """执行日期时间操作"""
        try:
            # 获取时区
            tz = pytz.timezone(timezone)
            now = datetime.now(tz)
            
            if operation == "now":
                return ToolResult.success_result(
                    output=f"当前时间 ({timezone}): {now.strftime(format)}",
                    data={
                        "datetime": now.isoformat(),
                        "timezone": timezone,
                        "formatted": now.strftime(format)
                    }
                )
            
            elif operation == "date":
                return ToolResult.success_result(
                    output=f"当前日期: {now.strftime('%Y-%m-%d')}",
                    data={
                        "date": now.strftime('%Y-%m-%d'),
                        "year": now.year,
                        "month": now.month,
                        "day": now.day,
                        "weekday": now.strftime('%A'),
                        "weekday_cn": self._weekday_cn(now.weekday())
                    }
                )
            
            elif operation == "time":
                return ToolResult.success_result(
                    output=f"当前时间: {now.strftime('%H:%M:%S')}",
                    data={
                        "time": now.strftime('%H:%M:%S'),
                        "hour": now.hour,
                        "minute": now.minute,
                        "second": now.second
                    }
                )
            
            elif operation == "add":
                delta = timedelta(days=days, hours=hours, minutes=minutes)
                result_dt = now + delta
                
                return ToolResult.success_result(
                    output=f"计算结果: {result_dt.strftime(format)}",
                    data={
                        "original": now.isoformat(),
                        "result": result_dt.isoformat(),
                        "delta": {
                            "days": days,
                            "hours": hours,
                            "minutes": minutes
                        }
                    }
                )
            
            elif operation == "diff":
                if not date_string:
                    return ToolResult.error_result("diff 操作需要提供 date_string 参数")
                
                date1 = self._parse_date(date_string, tz)
                date2 = self._parse_date(date_string_2, tz) if date_string_2 else now
                
                diff = date2 - date1
                
                return ToolResult.success_result(
                    output=f"日期差: {diff.days} 天 {diff.seconds // 3600} 小时",
                    data={
                        "date1": date1.isoformat(),
                        "date2": date2.isoformat(),
                        "diff_days": diff.days,
                        "diff_seconds": diff.seconds,
                        "total_seconds": diff.total_seconds()
                    }
                )
            
            elif operation == "format":
                if not date_string:
                    return ToolResult.error_result("format 操作需要提供 date_string 参数")
                
                dt = self._parse_date(date_string, tz)
                formatted = dt.strftime(format)
                
                return ToolResult.success_result(
                    output=f"格式化结果: {formatted}",
                    data={
                        "original": date_string,
                        "formatted": formatted,
                        "format": format
                    }
                )
            
            elif operation == "timezone":
                # 列出常用时区的当前时间
                timezones = [
                    ("北京", "Asia/Shanghai"),
                    ("东京", "Asia/Tokyo"),
                    ("纽约", "America/New_York"),
                    ("伦敦", "Europe/London"),
                    ("悉尼", "Australia/Sydney"),
                    ("UTC", "UTC"),
                ]
                
                times = []
                output_lines = []
                for name, tz_name in timezones:
                    tz_obj = pytz.timezone(tz_name)
                    time_in_tz = datetime.now(tz_obj)
                    times.append({
                        "name": name,
                        "timezone": tz_name,
                        "time": time_in_tz.strftime(format)
                    })
                    output_lines.append(f"{name} ({tz_name}): {time_in_tz.strftime(format)}")
                
                return ToolResult.success_result(
                    output="世界主要时区当前时间:\n" + "\n".join(output_lines),
                    data={"timezones": times}
                )
            
            else:
                return ToolResult.error_result(f"不支持的操作: {operation}")
                
        except pytz.exceptions.UnknownTimeZoneError:
            return ToolResult.error_result(f"未知时区: {timezone}")
        except Exception as e:
            return ToolResult.error_result(f"日期时间处理错误: {str(e)}")
    
    def _parse_date(self, date_string: str, tz) -> datetime:
        """解析日期字符串"""
        formats = [
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M",
            "%Y-%m-%d",
            "%Y/%m/%d %H:%M:%S",
            "%Y/%m/%d",
            "%m/%d/%Y",
            "%d-%m-%Y",
        ]
        
        for fmt in formats:
            try:
                dt = datetime.strptime(date_string, fmt)
                return tz.localize(dt)
            except ValueError:
                continue
        
        raise ValueError(f"无法解析日期: {date_string}")
    
    def _weekday_cn(self, weekday: int) -> str:
        """获取中文星期"""
        days = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
        return days[weekday]

