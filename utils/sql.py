"""
SQL工具模块
提供基础的数据库连接和操作服务
"""
from typing import Optional, List, Dict, Any, Tuple
import pymysql
from pymysql import Connection, cursors
from pymysql.err import OperationalError, IntegrityError, ProgrammingError
import logging

from config.database import twitter_config, youtube_config, arxiv_config
from utils.logger import get_logger


# 初始化日志记录器
logger = get_logger('sql_utils')

class DatabaseManager:
    """数据库管理类，提供数据库和表的操作"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        初始化数据库管理器
        
        Args:
            config: 数据库配置字典，包含host, port, user, password, database等
        """
        self.config = config.copy()
        self.database_name = config.get('database', '')
        # 连接时先不指定数据库，用于创建数据库
        self.connection_config = {k: v for k, v in config.items() if k != 'database'}
        self.connection: Optional[Connection] = None
    
    def connect(self, use_database: bool = True) -> bool:
        """
        连接到数据库
        
        Args:
            use_database: 是否使用指定的数据库，False时只连接MySQL服务器
            
        Returns:
            bool: 连接是否成功
        """
        try:
            if use_database:
                self.connection = pymysql.connect(**self.config)
            else:
                self.connection = pymysql.connect(**self.connection_config)
            
            return True
            
        except OperationalError as e:
            logger.error(f"数据库连接失败: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"连接数据库时发生未知错误: {str(e)}")
            return False
    
    def close(self):
        """关闭数据库连接"""
        if self.connection:
            self.connection.close()
            self.connection = None
    
    def create_database_if_not_exists(self) -> bool:
        """
        核验式创建数据库（如果不存在则创建）
        
        Returns:
            bool: 操作是否成功
        """
        if not self.database_name:
            logger.error("配置中未指定数据库名称")
            return False
        
        try:
            # 先连接到MySQL服务器（不指定数据库）
            if not self.connect(use_database=False):
                return False
            
            cursor = self.connection.cursor()
            
            # 检查数据库是否存在
            cursor.execute(f"SHOW DATABASES LIKE '{self.database_name}'")
            exists = cursor.fetchone()
            
            if not exists:
                # 创建数据库
                cursor.execute(f"CREATE DATABASE `{self.database_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
                self.connection.commit()
            else:
                pass
            
            cursor.close()
            self.close()
            
            # 重新连接到指定数据库
            return self.connect(use_database=True)
            
        except Exception as e:
            logger.error(f"创建数据库时发生错误: {str(e)}")
            return False
    
    def execute_query(self, sql: str, params: Optional[Tuple] = None, fetch: bool = True) -> Optional[List[Dict[str, Any]]]:
        """
        执行查询SQL语句
        
        Args:
            sql: SQL查询语句
            params: SQL参数元组
            fetch: 是否获取结果，默认为True
            
        Returns:
            List[Dict]: 查询结果列表，如果fetch=False则返回None
        """
        if not self.connection:
            logger.error("数据库未连接，请先调用connect()")
            return None
        
        try:
            cursor = self.connection.cursor(cursors.DictCursor)
            cursor.execute(sql, params)
            
            if fetch:
                results = cursor.fetchall()
                cursor.close()
                return results
            else:
                cursor.close()
                return None
                
        except Exception as e:
            logger.error(f"执行查询时发生错误: {str(e)}, SQL: {sql}")
            return None
    
    def execute_update(self, sql: str, params: Optional[Tuple] = None) -> bool:
        """
        执行更新SQL语句（INSERT, UPDATE, DELETE）
        
        Args:
            sql: SQL更新语句
            params: SQL参数元组
            
        Returns:
            bool: 操作是否成功
        """
        if not self.connection:
            logger.error("数据库未连接，请先调用connect()")
            return False
        
        try:
            cursor = self.connection.cursor()
            affected_rows = cursor.execute(sql, params)
            self.connection.commit()
            cursor.close()
            
            return True
            
        except IntegrityError as e:
            logger.warning(f"数据完整性错误: {str(e)}")
            self.connection.rollback()
            return False
        except Exception as e:
            logger.error(f"执行更新时发生错误: {str(e)}, SQL: {sql}")
            self.connection.rollback()
            return False
    
    def insert(self, table: str, data: Dict[str, Any], ignore_duplicate: bool = False) -> bool:
        """
        插入数据到表
        
        Args:
            table: 表名
            data: 要插入的数据字典
            ignore_duplicate: 是否忽略重复数据（使用INSERT IGNORE）
            
        Returns:
            bool: 插入是否成功
        """
        if not data:
            logger.warning("插入数据为空")
            return False
        
        columns = ', '.join([f"`{k}`" for k in data.keys()])
        placeholders = ', '.join(['%s'] * len(data))
        values = tuple(data.values())
        
        insert_type = "INSERT IGNORE" if ignore_duplicate else "INSERT"
        sql = f"{insert_type} INTO `{table}` ({columns}) VALUES ({placeholders})"
        
        return self.execute_update(sql, values)
    
    def select(self, table: str, where: Optional[str] = None, params: Optional[Tuple] = None, 
               columns: Optional[List[str]] = None, limit: Optional[int] = None) -> Optional[List[Dict[str, Any]]]:
        """
        查询表中的数据
        
        Args:
            table: 表名
            where: WHERE子句（不含WHERE关键字）
            params: SQL参数元组
            columns: 要查询的列列表，None表示查询所有列
            limit: 限制返回的行数
            
        Returns:
            List[Dict]: 查询结果列表
        """
        cols = ', '.join([f"`{col}`" for col in columns]) if columns else '*'
        sql = f"SELECT {cols} FROM `{table}`"
        
        if where:
            sql += f" WHERE {where}"
        
        if limit:
            sql += f" LIMIT {limit}"
        
        return self.execute_query(sql, params, fetch=True)
        
    def filter_non_existing(self, values: List[Any], field: str, table: str, database: Optional[str] = None) -> List[Any]:
        """
        过滤出数据库中不存在的值
        
        输入列表中的值与指定字段进行查询比对，只保留数据库中没有的值
        
        Args:
            values: 要查询比对的值列表
            field: 要查询的字段名
            table: 表名
            database: 数据库名，如果为None则使用配置中的数据库
            
        Returns:
            List[Any]: 数据库中不存在的值列表
        """
        if not values:
            logger.info("输入列表为空，返回空列表")
            return []
        
        if not self.connection:
            logger.error("数据库未连接，请先调用connect()")
            return []
        
        try:
            # 如果指定了数据库，先切换到该数据库
            if database and database != self.database_name:
                cursor = self.connection.cursor()
                cursor.execute(f"USE `{database}`")
                cursor.close()
                logger.info(f"切换到数据库: {database}")
            
            # 构建IN子句的占位符
            placeholders = ', '.join(['%s'] * len(values))
            
            # 查询数据库中已存在的值
            sql = f"SELECT DISTINCT `{field}` FROM `{table}` WHERE `{field}` IN ({placeholders})"
            
            cursor = self.connection.cursor()
            cursor.execute(sql, tuple(values))
            existing_values = cursor.fetchall()
            cursor.close()
            
            # 提取已存在的值（处理元组结果）
            existing_set = set()
            for row in existing_values:
                if isinstance(row, (list, tuple)):
                    existing_set.add(row[0])
                else:
                    existing_set.add(row)
            
            # 过滤出不在数据库中的值
            non_existing = [v for v in values if v not in existing_set]
                        
            return non_existing
            
        except ProgrammingError as e:
            logger.error(f"SQL语法错误: {str(e)}")
            return []
        except Exception as e:
            logger.error(f"过滤查询时发生错误: {str(e)}")
            return []
    
    def update(self, table: str, data: Dict[str, Any], where: str, params: Optional[Tuple] = None) -> bool:
        """
        更新表中的数据
        
        Args:
            table: 表名
            data: 要更新的数据字典
            where: WHERE子句（不含WHERE关键字）
            params: WHERE子句的参数元组
            
        Returns:
            bool: 更新是否成功
        """
        if not data:
            logger.warning("更新数据为空")
            return False
        
        set_clause = ', '.join([f"`{k}` = %s" for k in data.keys()])
        values = tuple(data.values())
        
        # 合并更新值和WHERE参数
        if params:
            all_params = values + params
        else:
            all_params = values
        
        sql = f"UPDATE `{table}` SET {set_clause} WHERE {where}"
        
        return self.execute_update(sql, all_params)
    
    def delete(self, table: str, where: str, params: Optional[Tuple] = None) -> bool:
        """
        删除表中的数据
        
        Args:
            table: 表名
            where: WHERE子句（不含WHERE关键字）
            params: WHERE子句的参数元组
            
        Returns:
            bool: 删除是否成功
        """
        sql = f"DELETE FROM `{table}` WHERE {where}"
        return self.execute_update(sql, params)
    
    def create_table(self, table: str, columns: Dict[str, str], primary_key: Optional[str] = None) -> bool:
        """
        创建表
        
        Args:
            table: 表名
            columns: 列定义字典，格式：{'column_name': 'VARCHAR(255) NOT NULL', ...}
            primary_key: 主键列名
            
        Returns:
            bool: 创建是否成功
        """
        if not columns:
            logger.warning("列定义为空")
            return False
        
        column_defs = ', '.join([f"`{k}` {v}" for k, v in columns.items()])
        
        if primary_key:
            column_defs += f", PRIMARY KEY (`{primary_key}`)"
        
        sql = f"CREATE TABLE IF NOT EXISTS `{table}` ({column_defs}) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci"
        
        return self.execute_update(sql)
    
    def drop_table(self, table: str) -> bool:
        """
        删除表
        
        Args:
            table: 表名
            
        Returns:
            bool: 删除是否成功
        """
        sql = f"DROP TABLE IF EXISTS `{table}`"
        return self.execute_update(sql)
    
    def table_exists(self, table: str) -> bool:
        """
        检查表是否存在
        
        Args:
            table: 表名
            
        Returns:
            bool: 表是否存在
        """
        sql = "SHOW TABLES LIKE %s"
        result = self.execute_query(sql, (table,))
        return result is not None and len(result) > 0


# 便捷函数：获取Twitter数据库管理器实例
def get_twitter_db() -> DatabaseManager:
    """
    获取Twitter数据库管理器实例
    
    Returns:
        DatabaseManager: 数据库管理器实例
    """
    return DatabaseManager(twitter_config)


# 便捷函数：获取YouTube数据库管理器实例
def get_youtube_db() -> DatabaseManager:
    """
    获取YouTube数据库管理器实例
    
    Returns:
        DatabaseManager: 数据库管理器实例
    """
    return DatabaseManager(youtube_config)


# 便捷函数：获取arXiv数据库管理器实例
def get_arxiv_db() -> DatabaseManager:
    """
    获取arXiv数据库管理器实例
    
    Returns:
        DatabaseManager: 数据库管理器实例
    """
    return DatabaseManager(arxiv_config)

