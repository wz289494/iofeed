"""
YouTube数据模型定义
用于数据校验和类型检查
"""
from typing import Optional
from pydantic import BaseModel, Field
from datetime import datetime


class YoutubeDataModel(BaseModel):
    """
    YouTube视频数据模型
    用于校验和类型检查
    """

    # 基础字段（解析器输出）
    id: int = Field(..., description="由 link 经 SHA256 衍生的数值 ID", gt=0)
    title: str = Field(..., description="视频标题（原文）", min_length=1)
    description: str = Field(..., description="视频摘要/描述（原文，已去 HTML）", min_length=1)
    link: str = Field(..., description="视频链接", pattern=r'^https?://')
    pub_date: str = Field(..., description="发布时间（RSS 格式）", min_length=1)
    author: str = Field(..., description="作者/频道名", min_length=1)

    # 增强字段
    title_cn: Optional[str] = Field(None, description="中文标题（translate_title_description）")
    description_cn: Optional[str] = Field(None, description="中文摘要/描述（translate_title_description）")
    subtitle: Optional[str] = Field(None, description="英文字幕（仅 en，来自字幕接口，add_subtitle）")
    summary: Optional[str] = Field(None, description="按大纲生成的结构化摘要（-sum 内正文，add_summary）")

    class Config:
        """Pydantic配置"""
        populate_by_name = True
        validate_assignment = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

    @classmethod
    def get_database_schema(cls) -> dict[str, str]:
        """
        获取数据库表结构定义（MySQL格式）

        Returns:
            dict: 列名到MySQL数据类型定义的映射
        """
        return {
            'id': 'BIGINT UNSIGNED NOT NULL',
            'title': 'VARCHAR(500) NOT NULL',
            'description': 'TEXT NOT NULL',
            'link': 'VARCHAR(500) NOT NULL',
            'pub_date': 'VARCHAR(100) NOT NULL',
            'author': 'VARCHAR(100) NOT NULL',
            'title_cn': 'VARCHAR(500)',
            'description_cn': 'TEXT',
            'subtitle': 'TEXT',
            'summary': 'TEXT'
        }

    @classmethod
    def get_create_table_sql(cls, table_name: str = 'youtube_data') -> str:
        """
        生成创建表的SQL语句

        Args:
            table_name: 表名，默认为'youtube_data'

        Returns:
            str: CREATE TABLE SQL语句
        """
        schema = cls.get_database_schema()
        column_defs = []

        for col_name, col_type in schema.items():
            column_defs.append(f"`{col_name}` {col_type}")

        column_defs.append("PRIMARY KEY (`id`)")
        column_defs.append("INDEX `idx_link` (`link`)")
        column_defs.append("INDEX `idx_author` (`author`)")

        columns_sql = ',\n    '.join(column_defs)

        sql = f"""CREATE TABLE IF NOT EXISTS `{table_name}` (
    {columns_sql}
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci"""

        return sql

    def to_db_dict(self) -> dict:
        """
        转换为数据库存储格式的字典

        Returns:
            dict: 适合数据库存储的数据字典
        """
        data = self.model_dump(exclude_none=False)
        db_data = {}
        for key, value in data.items():
            if value is None:
                if key in ['title_cn', 'description_cn', 'subtitle', 'summary']:
                    db_data[key] = None
                else:
                    db_data[key] = value
            else:
                db_data[key] = value
        return db_data


def validate_youtube_data(data: dict) -> YoutubeDataModel:
    """
    验证YouTube数据是否符合模型定义

    Args:
        data: 要验证的数据字典

    Returns:
        YoutubeDataModel: 验证后的数据模型实例

    Raises:
        ValidationError: 如果数据不符合模型定义
    """
    return YoutubeDataModel(**data)


def validate_youtube_dataframe_row(row: dict) -> YoutubeDataModel:
    """
    验证DataFrame行数据是否符合模型定义

    Args:
        row: DataFrame的一行数据（字典格式）

    Returns:
        YoutubeDataModel: 验证后的数据模型实例

    Raises:
        ValidationError: 如果数据不符合模型定义
    """
    return YoutubeDataModel(**row)
