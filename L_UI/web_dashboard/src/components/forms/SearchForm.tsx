/**
 * 搜索表单组件
 * 统一的搜索功能，支持股票搜索、策略搜索、历史记录搜索等
 * 集成自动完成、搜索建议、历史记录功能
 */

import React, { useState, useEffect, useCallback, useMemo } from 'react'
import {
  AutoComplete,
  Input,
  Select,
  Button,
  Space,
  Tag,
  Divider,
  Typography,
  Empty,
  Spin
} from 'antd'
import {
  SearchOutlined,
  HistoryOutlined,
  StarOutlined,
  DeleteOutlined,
  FilterOutlined
} from '@ant-design/icons'
import { debounce } from 'lodash-es'

const { Option } = Select
const { Text } = Typography

export interface SearchOption {
  value: string
  label: string
  type?: string
  description?: string
  extra?: any
}

export interface SearchFormProps {
  placeholder?: string
  searchType?: 'stock' | 'strategy' | 'order' | 'general'
  onSearch?: (query: string, filters?: Record<string, any>) => void
  onSelect?: (option: SearchOption) => void
  className?: string
  showFilters?: boolean
  showHistory?: boolean
  maxHistoryItems?: number
}

export const SearchForm: React.FC<SearchFormProps> = ({
  placeholder = '请输入搜索内容',
  searchType = 'general',
  onSearch,
  onSelect,
  className = '',
  showFilters = true,
  showHistory = true,
  maxHistoryItems = 10
}) => {
  const [searchQuery, setSearchQuery] = useState('')
  const [options, setOptions] = useState<SearchOption[]>([])
  const [loading, setLoading] = useState(false)
  const [searchHistory, setSearchHistory] = useState<string[]>([])
  const [filters, setFilters] = useState<Record<string, any>>({})
  const [showFilterPanel, setShowFilterPanel] = useState(false)

  // 从localStorage加载搜索历史
  useEffect(() => {
    if (showHistory) {
      const key = `search_history_${searchType}`
      const history = JSON.parse(localStorage.getItem(key) || '[]')
      setSearchHistory(history.slice(0, maxHistoryItems))
    }
  }, [showHistory, searchType, maxHistoryItems])

  // 保存搜索历史
  const saveToHistory = useCallback((query: string) => {
    if (!showHistory || !query.trim()) return

    const key = `search_history_${searchType}`
    const history = JSON.parse(localStorage.getItem(key) || '[]')
    
    // 去重并添加到历史记录前面
    const newHistory = [query, ...history.filter(item => item !== query)]
      .slice(0, maxHistoryItems)
    
    localStorage.setItem(key, JSON.stringify(newHistory))
    setSearchHistory(newHistory)
  }, [showHistory, searchType, maxHistoryItems])

  // 清除搜索历史
  const clearHistory = useCallback(() => {
    const key = `search_history_${searchType}`
    localStorage.removeItem(key)
    setSearchHistory([])
  }, [searchType])

  // 防抖搜索
  const debouncedSearch = useMemo(
    () => debounce(async (query: string) => {
      if (!query.trim()) {
        setOptions([])
        return
      }

      setLoading(true)
      
      try {
        const results = await performSearch(query, searchType, filters)
        setOptions(results)
      } catch (error) {
        console.error('搜索失败:', error)
        setOptions([])
      } finally {
        setLoading(false)
      }
    }, 300),
    [searchType, filters]
  )

  // 输入变化处理
  const handleInputChange = (value: string) => {
    setSearchQuery(value)
    debouncedSearch(value)
  }

  // 搜索执行
  const handleSearch = (query: string = searchQuery) => {
    if (query.trim()) {
      saveToHistory(query)
      onSearch?.(query, filters)
    }
  }

  // 选项选择
  const handleSelect = (value: string, option: any) => {
    setSearchQuery(value)
    saveToHistory(value)
    onSelect?.(option)
  }

  // 渲染搜索选项
  const renderOption = (option: SearchOption) => {
    return (
      <Option key={option.value} value={option.value} option={option}>
        <div className="search-option">
          <div className="option-content">
            <Text strong>{option.label}</Text>
            {option.type && (
              <Tag size="small" color="blue" style={{ marginLeft: 8 }}>
                {option.type}
              </Tag>
            )}
          </div>
          {option.description && (
            <div className="option-description">
              <Text type="secondary" style={{ fontSize: 12 }}>
                {option.description}
              </Text>
            </div>
          )}
        </div>
      </Option>
    )
  }

  // 渲染历史记录
  const renderHistory = () => {
    if (!showHistory || searchHistory.length === 0) return null

    return (
      <div className="search-history">
        <div className="history-header">
          <Text type="secondary">
            <HistoryOutlined /> 搜索历史
          </Text>
          <Button 
            type="link" 
            size="small" 
            icon={<DeleteOutlined />}
            onClick={clearHistory}
          >
            清除
          </Button>
        </div>
        <div className="history-items">
          {searchHistory.map((item, index) => (
            <Tag
              key={index}
              style={{ margin: '2px', cursor: 'pointer' }}
              onClick={() => {
                setSearchQuery(item)
                handleSearch(item)
              }}
            >
              {item}
            </Tag>
          ))}
        </div>
      </div>
    )
  }

  // 渲染过滤器
  const renderFilters = () => {
    if (!showFilters) return null

    const filterOptions = getFilterOptions(searchType)

    return (
      <div className="search-filters">
        <Button
          type="text"
          icon={<FilterOutlined />}
          onClick={() => setShowFilterPanel(!showFilterPanel)}
        >
          筛选条件
        </Button>
        
        {showFilterPanel && (
          <div className="filter-panel">
            <Row gutter={8}>
              {filterOptions.map(filter => (
                <Col key={filter.key} span={filter.span || 8}>
                  <Select
                    placeholder={filter.placeholder}
                    style={{ width: '100%' }}
                    allowClear
                    value={filters[filter.key]}
                    onChange={(value) => setFilters(prev => ({ ...prev, [filter.key]: value }))}
                  >
                    {filter.options.map(opt => (
                      <Option key={opt.value} value={opt.value}>{opt.label}</Option>
                    ))}
                  </Select>
                </Col>
              ))}
            </Row>
          </div>
        )}
      </div>
    )
  }

  return (
    <div className={`search-form ${className}`}>
      <Space.Compact style={{ width: '100%' }}>
        <AutoComplete
          style={{ flex: 1 }}
          value={searchQuery}
          placeholder={placeholder}
          onChange={handleInputChange}
          onSelect={handleSelect}
          notFoundContent={
            loading ? <Spin size="small" /> : 
            searchQuery ? <Empty description="无搜索结果" image={Empty.PRESENTED_IMAGE_SIMPLE} /> : null
          }
          filterOption={false}
        >
          {options.map(renderOption)}
        </AutoComplete>
        
        <Button
          type="primary"
          icon={<SearchOutlined />}
          onClick={() => handleSearch()}
          loading={loading}
        >
          搜索
        </Button>
      </Space.Compact>

      {renderFilters()}
      {renderHistory()}
    </div>
  )
}

// 执行搜索的模拟函数
async function performSearch(query: string, type: string, filters: Record<string, any>): Promise<SearchOption[]> {
  // 模拟API延迟
  await new Promise(resolve => setTimeout(resolve, 200))
  
  const results: SearchOption[] = []
  
  switch (type) {
    case 'stock':
      // 模拟股票搜索结果
      const stocks = [
        { code: '000001.SZ', name: '平安银行', industry: '银行' },
        { code: '600036.SH', name: '招商银行', industry: '银行' },
        { code: '000002.SZ', name: '万科A', industry: '房地产' },
        { code: '600519.SH', name: '贵州茅台', industry: '白酒' }
      ]
      
      stocks
        .filter(stock => 
          stock.code.includes(query) || 
          stock.name.includes(query) ||
          stock.industry.includes(query)
        )
        .forEach(stock => {
          results.push({
            value: stock.code,
            label: `${stock.code} ${stock.name}`,
            type: stock.industry,
            description: `行业: ${stock.industry}`
          })
        })
      break

    case 'strategy':
      // 模拟策略搜索结果
      const strategies = [
        { id: 'trend_001', name: '趋势跟踪策略', type: '趋势' },
        { id: 'mean_001', name: '均值回归策略', type: '回归' },
        { id: 'momentum_001', name: '动量突破策略', type: '动量' }
      ]
      
      strategies
        .filter(strategy => 
          strategy.name.includes(query) || 
          strategy.type.includes(query)
        )
        .forEach(strategy => {
          results.push({
            value: strategy.id,
            label: strategy.name,
            type: strategy.type,
            description: `策略ID: ${strategy.id}`
          })
        })
      break

    default:
      // 通用搜索
      results.push({
        value: query,
        label: `搜索 "${query}"`,
        type: '通用'
      })
  }
  
  return results
}

// 获取过滤选项
function getFilterOptions(searchType: string) {
  switch (searchType) {
    case 'stock':
      return [
        {
          key: 'market',
          placeholder: '选择市场',
          span: 6,
          options: [
            { value: 'SZ', label: '深交所' },
            { value: 'SH', label: '上交所' }
          ]
        },
        {
          key: 'industry',
          placeholder: '选择行业',
          span: 6,
          options: [
            { value: 'bank', label: '银行' },
            { value: 'tech', label: '科技' },
            { value: 'medical', label: '医药' },
            { value: 'energy', label: '能源' }
          ]
        },
        {
          key: 'cap',
          placeholder: '选择市值',
          span: 6,
          options: [
            { value: 'large', label: '大盘股' },
            { value: 'mid', label: '中盘股' },
            { value: 'small', label: '小盘股' }
          ]
        }
      ]
      
    case 'strategy':
      return [
        {
          key: 'status',
          placeholder: '策略状态',
          span: 8,
          options: [
            { value: 'active', label: '运行中' },
            { value: 'inactive', label: '已停止' },
            { value: 'error', label: '异常' }
          ]
        },
        {
          key: 'performance',
          placeholder: '收益表现',
          span: 8,
          options: [
            { value: 'excellent', label: '优秀(>20%)' },
            { value: 'good', label: '良好(10-20%)' },
            { value: 'average', label: '一般(0-10%)' },
            { value: 'poor', label: '较差(<0%)' }
          ]
        }
      ]

    default:
      return []
  }
}