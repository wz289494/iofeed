"""
Twitter数据模型定义
用于数据校验和类型检查
"""
from typing import Optional, Literal
from pydantic import BaseModel, Field, field_validator, model_validator
from datetime import datetime


class TwitterDataModel(BaseModel):
    """
    Twitter推文数据模型
    用于校验和类型检查
    """
    
    # 基础字段
    id: int = Field(..., description="数值ID（从link通过SHA256加密生成）", gt=0)
    title: str = Field(..., description="原始推文标题", min_length=1)
    description: str = Field(..., description="推文原文描述", min_length=1)
    link: str = Field(..., description="推文链接", pattern=r'^https?://')
    pub_date: str = Field(..., description="发布时间（RSS格式）", min_length=1)
    author: str = Field(..., description="作者/发布账号", min_length=1)
    
    # 增强字段
    category: Optional[Literal['模型更新', '应用产品', '技术报告', '资本市场', '前沿观点']] = Field(
        None, 
        description="领域分类"
    )
    
    source_reliability: Optional[int] = Field(
        None,
        description="来源可靠性评分",
        ge=1,
        le=8
    )
    
    information_completeness: Optional[int] = Field(
        None,
        description="信息完整度评分",
        ge=1,
        le=8
    )
    
    information_quality: Optional[int] = Field(
        None,
        description="信息质量评分",
        ge=1,
        le=8
    )
    
    score: Optional[float] = Field(
        None,
        description="总分（加权平均）",
        ge=0.0,
        le=10.4  # 最大可能值：8 * 0.6 + 8 * 0.3 + 8 * 0.4 = 10.4
    )
    
    concern: Optional[str] = Field(
        None,
        description="领域匹配标签（如果匹配）或'无'"
    )
    
    title_cn: Optional[str] = Field(
        None,
        description="凝练标题（LLM生成）"
    )
    
    summary_cn: Optional[str] = Field(
        None,
        description="翔实摘要（LLM生成）"
    )
    
    @field_validator('score', mode='after')
    @classmethod
    def validate_score(cls, v: Optional[float]) -> Optional[float]:
        """
        验证总分（四舍五入到2位小数）
        """
        if v is None:
            return v
        return round(v, 2)
    
    @model_validator(mode='after')
    def validate_score_calculation(self):
        """
        验证总分是否与各维度分数匹配
        计算公式：source_reliability * 0.6 + information_completeness * 0.3 + information_quality * 0.4
        """
        if self.score is not None:
            reliability = self.source_reliability
            completeness = self.information_completeness
            quality = self.information_quality
            
            # 如果所有维度都有值，验证总分是否正确
            if reliability is not None and completeness is not None and quality is not None:
                expected_score = round(reliability * 0.6 + completeness * 0.3 + quality * 0.4, 2)
                if abs(self.score - expected_score) > 0.01:  # 允许浮点数误差
                    raise ValueError(f"总分 {self.score} 与各维度分数计算不匹配，期望值: {expected_score}")
        
        return self
    
    @field_validator('concern', mode='after')
    @classmethod
    def validate_concern(cls, v: Optional[str]) -> Optional[str]:
        """验证concern字段"""
        if v is None:
            return v
        if v == '无':
            return v
        # 如果concern不是'无'，应该是有效的标签（这里可以根据实际配置验证）
        return v
    
    class Config:
        """Pydantic配置"""
        # 允许使用字段别名
        populate_by_name = True
        # 验证赋值
        validate_assignment = True
        # JSON编码器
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
            'category': 'VARCHAR(50)',
            'source_reliability': 'TINYINT UNSIGNED',
            'information_completeness': 'TINYINT UNSIGNED',
            'information_quality': 'TINYINT UNSIGNED',
            'score': 'DECIMAL(3,2)',
            'concern': 'VARCHAR(100)',
            'title_cn': 'VARCHAR(500)',
            'summary_cn': 'TEXT'
        }
    
    @classmethod
    def get_create_table_sql(cls, table_name: str = 'twitter_data') -> str:
        """
        生成创建表的SQL语句
        
        Args:
            table_name: 表名，默认为'twitter_data'
            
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
        column_defs.append("INDEX `idx_concern` (`concern`)")
        column_defs.append("INDEX `idx_score` (`score`)")
        column_defs.append("INDEX `idx_link` (`link`)")
        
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
        
        # 确保所有字段都有值（None转换为合适的默认值）
        db_data = {}
        for key, value in data.items():
            if value is None:
                # 根据字段类型设置默认值
                if key in ['category', 'concern', 'title_cn', 'summary_cn']:
                    db_data[key] = None  # 字符串字段保持None
                elif key in ['source_reliability', 'information_completeness', 'information_quality']:
                    db_data[key] = None  # 整数字段保持None
                elif key == 'score':
                    db_data[key] = None  # 浮点数字段保持None
                else:
                    db_data[key] = value
            else:
                db_data[key] = value
        
        return db_data


def validate_twitter_data(data: dict) -> TwitterDataModel:
    """
    验证Twitter数据是否符合模型定义
    
    Args:
        data: 要验证的数据字典
        
    Returns:
        TwitterDataModel: 验证后的数据模型实例
        
    Raises:
        ValidationError: 如果数据不符合模型定义
    """
    return TwitterDataModel(**data)


def validate_twitter_dataframe_row(row: dict) -> TwitterDataModel:
    """
    验证DataFrame行数据是否符合模型定义
    
    Args:
        row: DataFrame的一行数据（字典格式）
        
    Returns:
        TwitterDataModel: 验证后的数据模型实例
        
    Raises:
        ValidationError: 如果数据不符合模型定义
    """
    return TwitterDataModel(**row)
