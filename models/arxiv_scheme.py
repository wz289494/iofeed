"""
arXiv数据模型定义
用于数据校验和类型检查
"""
from typing import Optional, Literal
from pydantic import BaseModel, Field
from datetime import datetime


class ArxivDataModel(BaseModel):
    """
    arXiv论文数据模型
    用于校验和类型检查
    """
    
    # 基础字段（解析器输出）
    id: int = Field(..., description="数值ID（从link通过SHA256加密生成）", gt=0)
    title: str = Field(..., description="论文标题（原文）", min_length=1)
    description: str = Field(..., description="论文摘要/描述（原文）", min_length=1)
    link: str = Field(..., description="论文链接", pattern=r'^https?://')
    pub_date: str = Field(..., description="发布时间（RSS格式）", min_length=1)
    author: str = Field(..., description="作者", min_length=1)
    
    # 扩展字段（从parser中）
    updated: Optional[str] = Field(None, description="更新时间（RSS格式）")
    link_doi: Optional[str] = Field(None, description="DOI链接")
    link_pdf: Optional[str] = Field(None, description="PDF链接")
    comment: Optional[str] = Field(None, description="评论")
    journal_ref: Optional[str] = Field(None, description="期刊引用")
    arxiv_id: Optional[str] = Field(None, description="arXiv ID")
    doi: Optional[str] = Field(None, description="DOI")
    
    # 增强字段（从augmenter中）
    category: Optional[Literal[
        '基础架构与预训练',
        '推理加速与压缩',
        '模型对齐与微调',
        '能力增强工程',
        '基于LLM的框架及应用',
        '垂直领域实践',
        '评测基准与数据集',
        '伦理偏见与安全审核'
    ]] = Field(None, description="领域分类")
    
    title_cn: Optional[str] = Field(None, description="中文标题（translate_title_description）")
    description_cn: Optional[str] = Field(None, description="中文摘要/描述（translate_title_description）")
    solution: Optional[str] = Field(None, description="论文解决了什么问题的一句话概括")
    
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
            'updated': 'VARCHAR(100)',
            'link_doi': 'VARCHAR(500)',
            'link_pdf': 'VARCHAR(500)',
            'comment': 'TEXT',
            'journal_ref': 'VARCHAR(500)',
            'arxiv_id': 'VARCHAR(200)',
            'doi': 'VARCHAR(200)',
            'category': 'VARCHAR(50)',
            'title_cn': 'VARCHAR(500)',
            'description_cn': 'TEXT',
            'solution': 'VARCHAR(500)'
        }
    
    @classmethod
    def get_create_table_sql(cls, table_name: str = 'arxiv_data') -> str:
        """
        生成创建表的SQL语句
        
        Args:
            table_name: 表名，默认为'arxiv_data'
            
        Returns:
            str: CREATE TABLE SQL语句
        """
        schema = cls.get_database_schema()
        column_defs = []
        
        for col_name, col_type in schema.items():
            column_defs.append(f"`{col_name}` {col_type}")
        
        # 添加主键
        column_defs.append("PRIMARY KEY (`id`)")
        
        # 添加索引
        column_defs.append("INDEX `idx_category` (`category`)")
        column_defs.append("INDEX `idx_link` (`link`)")
        column_defs.append("INDEX `idx_author` (`author`)")
        column_defs.append("INDEX `idx_arxiv_id` (`arxiv_id`)")
        column_defs.append("INDEX `idx_doi` (`doi`)")
        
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
                # 根据字段类型设置默认值
                if key in ['updated', 'link_doi', 'link_pdf', 'comment', 'journal_ref', 
                          'arxiv_id', 'doi', 'category', 'title_cn', 'description_cn', 'solution']:
                    db_data[key] = None  # 字符串字段保持None
                else:
                    db_data[key] = value
            else:
                db_data[key] = value
        return db_data


def validate_arxiv_data(data: dict) -> ArxivDataModel:
    """
    验证arXiv数据是否符合模型定义
    
    Args:
        data: 要验证的数据字典
        
    Returns:
        ArxivDataModel: 验证后的数据模型实例
        
    Raises:
        ValidationError: 如果数据不符合模型定义
    """
    return ArxivDataModel(**data)


def validate_arxiv_dataframe_row(row: dict) -> ArxivDataModel:
    """
    验证DataFrame行数据是否符合模型定义
    
    Args:
        row: DataFrame的一行数据（字典格式）
        
    Returns:
        ArxivDataModel: 验证后的数据模型实例
        
    Raises:
        ValidationError: 如果数据不符合模型定义
    """
    return ArxivDataModel(**row)
