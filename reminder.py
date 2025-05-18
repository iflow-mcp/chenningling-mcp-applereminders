# reminder.py
from mcp.server.fastmcp import FastMCP
import logging
import subprocess
import json
from datetime import datetime

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('reminder_mcp')

# 创建 MCP 服务器
mcp = FastMCP("AppleReminder")

@mcp.tool()
def create_reminder(title: str, notes: str = "", date: str = "", time: str = "") -> dict:
    """
    创建苹果提醒事项
    
    参数:
        title: 提醒事项标题（必填）
        notes: 提醒事项备注（选填）
        date: 提醒日期，格式为 YYYY-MM-DD（选填）
        time: 提醒时间，格式为 HH:MM:SS（选填，需要提供 date 才有效）
    
    返回:
        包含创建结果的字典
    """
    try:
        logger.info(f"创建提醒事项: {title}, 备注: {notes}, 日期: {date}, 时间: {time}")
        
        # 构建 AppleScript 命令
        script = create_reminder_applescript(title, notes, date, time)
        
        # 输出完整脚本以便调试
        logger.info("生成的 AppleScript:")
        logger.info("-----------------------------")
        logger.info(script)
        logger.info("-----------------------------")
        
        # 执行 AppleScript
        logger.info("正在执行 AppleScript...")
        result = run_applescript(script)
        logger.info(f"AppleScript 执行结果: '{result.strip()}'")
        
        # 更宽松的成功判断条件
        if result.strip() and not result.lower().startswith("error"):
            # 如果有返回值且不是错误消息，则认为成功
            reminder_id = result.strip()
            logger.info(f"提醒事项创建成功，ID: {reminder_id}")
            return {
                "success": True,
                "message": "提醒事项创建成功",
                "reminder_id": reminder_id,
                "details": {
                    "title": title,
                    "notes": notes,
                    "date": date,
                    "time": time
                }
            }
        else:
            logger.error(f"创建提醒事项失败: {result}")
            return {
                "success": False,
                "message": f"创建提醒事项失败: {result}"
            }
    except Exception as e:
        logger.error(f"创建提醒事项时出错: {str(e)}")
        return {
            "success": False,
            "message": f"创建提醒事项时出错: {str(e)}"
        }

def create_reminder_applescript(title, notes, date, time):
    """
    创建用于添加提醒事项的 AppleScript 脚本
    """
    # 基本脚本 - 创建提醒事项
    script = f'''
    tell application "Reminders"
        set newReminder to make new reminder with properties {{name:"{escape_quotes(title)}"}}
    '''
    
    # 添加备注（如果提供）
    if notes:
        script += f'\n        set body of newReminder to "{escape_quotes(notes)}"'
    
    # 添加提醒日期和时间（如果提供）
    if date:
        try:
            # 解析日期
            date_obj = datetime.strptime(date, "%Y-%m-%d")
            
            # 设置日期的 AppleScript
            script += f'''
            -- 设置提醒日期
            set dueDate to current date
            set year of dueDate to {date_obj.year}
            set month of dueDate to {date_obj.month}
            set day of dueDate to {date_obj.day}
            '''
            
            # 如果还提供了时间，则设置时间
            if time:
                try:
                    # 解析时间
                    time_obj = datetime.strptime(time, "%H:%M:%S")
                    
                    # 设置时间的 AppleScript
                    script += f'''
            -- 设置提醒时间
            set hours of dueDate to {time_obj.hour}
            set minutes of dueDate to {time_obj.minute}
            set seconds of dueDate to {time_obj.second}
            '''
                except ValueError:
                    logger.warning(f"无效的时间格式: {time}，将只使用日期")
            
            # 设置提醒日期时间
            script += '''
            set due date of newReminder to dueDate
            '''
        except ValueError:
            logger.warning(f"无效的日期格式: {date}，将不设置提醒日期")
    
    # 完成脚本 - 保存提醒事项并返回 ID
    script += '''
        save
        return id of newReminder as string
    end tell
    '''
    
    return script

def escape_quotes(text):
    """
    转义字符串中的引号，以便在 AppleScript 中使用
    """
    return text.replace('"', '\\"')

def run_applescript(script):
    """
    执行 AppleScript 并返回结果
    """
    process = subprocess.Popen(
        ['osascript', '-e', script],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    stdout, stderr = process.communicate()
    
    if process.returncode != 0:
        raise Exception(f"AppleScript 执行失败: {stderr}")
    
    return stdout

# 启动服务器
if __name__ == "__main__":
    mcp.run(transport="stdio")
