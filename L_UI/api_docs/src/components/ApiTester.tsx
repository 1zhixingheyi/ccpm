/**
 * API测试器组件
 * 
 * 功能特性:
 * - 交互式API接口测试
 * - 参数输入和验证
 * - 实时响应展示
 * - 认证令牌管理
 * - 请求历史记录
 */

import React, { useState, useEffect } from 'react';
import './ApiTester.css';

interface ApiEndpoint {
  method: 'GET' | 'POST' | 'PUT' | 'DELETE' | 'PATCH';
  path: string;
  summary: string;
  description?: string;
  parameters?: Parameter[];
  requestBody?: RequestBody;
  responses: { [key: string]: Response };
}

interface Parameter {
  name: string;
  in: 'path' | 'query' | 'header' | 'cookie';
  required?: boolean;
  schema: {
    type: string;
    format?: string;
    enum?: string[];
    default?: any;
  };
  description?: string;
}

interface RequestBody {
  required?: boolean;
  content: {
    [mediaType: string]: {
      schema: any;
      examples?: any;
    };
  };
}

interface Response {
  description: string;
  content?: {
    [mediaType: string]: {
      schema: any;
      examples?: any;
    };
  };
}

interface TestResult {
  id: string;
  timestamp: string;
  method: string;
  url: string;
  status: number;
  statusText: string;
  headers: { [key: string]: string };
  data: any;
  duration: number;
  error?: string;
}

/**
 * API测试器主组件
 */
const ApiTester: React.FC = () => {
  const [selectedEndpoint, setSelectedEndpoint] = useState<ApiEndpoint | null>(null);
  const [parameters, setParameters] = useState<{ [key: string]: any }>({});
  const [requestBody, setRequestBody] = useState<string>('');
  const [authToken, setAuthToken] = useState<string>('');
  const [testResults, setTestResults] = useState<TestResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [endpoints, setEndpoints] = useState<ApiEndpoint[]>([]);

  // 组件挂载时加载API端点
  useEffect(() => {
    loadApiEndpoints();
    loadAuthToken();
    loadTestHistory();
  }, []);

  // 加载API端点列表
  const loadApiEndpoints = async () => {
    try {
      const response = await fetch('/openapi.json');
      const openApiSpec = await response.json();
      
      const endpointList: ApiEndpoint[] = [];
      
      Object.entries(openApiSpec.paths || {}).forEach(([path, pathData]: [string, any]) => {
        Object.entries(pathData).forEach(([method, methodData]: [string, any]) => {
          if (['get', 'post', 'put', 'delete', 'patch'].includes(method)) {
            endpointList.push({
              method: method.toUpperCase() as any,
              path,
              summary: methodData.summary || `${method.toUpperCase()} ${path}`,
              description: methodData.description,
              parameters: methodData.parameters,
              requestBody: methodData.requestBody,
              responses: methodData.responses || {}
            });
          }
        });
      });
      
      setEndpoints(endpointList);
      
      if (endpointList.length > 0) {
        setSelectedEndpoint(endpointList[0]);
      }
      
    } catch (error) {
      console.error('加载API端点失败:', error);
    }
  };

  // 加载认证令牌
  const loadAuthToken = () => {
    const token = localStorage.getItem('api_token') || '';
    setAuthToken(token);
  };

  // 加载测试历史
  const loadTestHistory = () => {
    try {
      const history = JSON.parse(localStorage.getItem('api_test_history') || '[]');
      setTestResults(history.slice(0, 50)); // 只保留最近50条
    } catch (error) {
      console.error('加载测试历史失败:', error);
    }
  };

  // 保存认证令牌
  const saveAuthToken = (token: string) => {
    setAuthToken(token);
    localStorage.setItem('api_token', token);
  };

  // 保存测试历史
  const saveTestHistory = (result: TestResult) => {
    const newHistory = [result, ...testResults].slice(0, 50);
    setTestResults(newHistory);
    localStorage.setItem('api_test_history', JSON.stringify(newHistory));
  };

  // 执行API测试
  const executeTest = async () => {
    if (!selectedEndpoint) return;

    setLoading(true);
    const startTime = Date.now();

    try {
      // 构建请求URL
      let url = selectedEndpoint.path;
      const queryParams = new URLSearchParams();

      // 处理路径参数和查询参数
      selectedEndpoint.parameters?.forEach(param => {
        const value = parameters[param.name];
        if (value !== undefined && value !== '') {
          if (param.in === 'path') {
            url = url.replace(`{${param.name}}`, encodeURIComponent(value));
          } else if (param.in === 'query') {
            queryParams.append(param.name, value);
          }
        }
      });

      if (queryParams.toString()) {
        url += '?' + queryParams.toString();
      }

      // 构建请求配置
      const requestConfig: RequestInit = {
        method: selectedEndpoint.method,
        headers: {
          'Content-Type': 'application/json',
          'User-Agent': 'lianghuakaifa_v2-api-tester',
        },
      };

      // 添加认证头
      if (authToken) {
        (requestConfig.headers as any)['Authorization'] = `Bearer ${authToken}`;
      }

      // 添加自定义头部参数
      selectedEndpoint.parameters?.forEach(param => {
        const value = parameters[param.name];
        if (param.in === 'header' && value !== undefined && value !== '') {
          (requestConfig.headers as any)[param.name] = value;
        }
      });

      // 添加请求体
      if (['POST', 'PUT', 'PATCH'].includes(selectedEndpoint.method) && requestBody) {
        requestConfig.body = requestBody;
      }

      // 发送请求
      const response = await fetch(url, requestConfig);
      const responseData = await response.text();
      
      let parsedData;
      try {
        parsedData = JSON.parse(responseData);
      } catch {
        parsedData = responseData;
      }

      const duration = Date.now() - startTime;

      // 构建测试结果
      const result: TestResult = {
        id: Date.now().toString(),
        timestamp: new Date().toISOString(),
        method: selectedEndpoint.method,
        url,
        status: response.status,
        statusText: response.statusText,
        headers: Object.fromEntries(response.headers.entries()),
        data: parsedData,
        duration
      };

      saveTestHistory(result);

    } catch (error) {
      const duration = Date.now() - startTime;
      
      const result: TestResult = {
        id: Date.now().toString(),
        timestamp: new Date().toISOString(),
        method: selectedEndpoint.method,
        url,
        status: 0,
        statusText: 'Network Error',
        headers: {},
        data: null,
        duration,
        error: error instanceof Error ? error.message : '未知错误'
      };

      saveTestHistory(result);
    } finally {
      setLoading(false);
    }
  };

  // 生成示例请求体
  const generateExampleRequestBody = () => {
    if (!selectedEndpoint?.requestBody) return;

    const content = selectedEndpoint.requestBody.content;
    const jsonContent = content['application/json'];
    
    if (jsonContent?.examples) {
      const exampleKey = Object.keys(jsonContent.examples)[0];
      const example = jsonContent.examples[exampleKey];
      setRequestBody(JSON.stringify(example.value || example, null, 2));
    } else if (jsonContent?.schema) {
      // 基于schema生成示例
      const example = generateSchemaExample(jsonContent.schema);
      setRequestBody(JSON.stringify(example, null, 2));
    }
  };

  // 基于schema生成示例数据
  const generateSchemaExample = (schema: any): any => {
    if (schema.example) return schema.example;

    switch (schema.type) {
      case 'object':
        const obj: any = {};
        if (schema.properties) {
          Object.entries(schema.properties).forEach(([key, prop]: [string, any]) => {
            obj[key] = generateSchemaExample(prop);
          });
        }
        return obj;
      
      case 'array':
        return schema.items ? [generateSchemaExample(schema.items)] : [];
      
      case 'string':
        if (schema.enum) return schema.enum[0];
        if (schema.format === 'date') return '2024-01-01';
        if (schema.format === 'date-time') return '2024-01-01T00:00:00Z';
        if (schema.format === 'email') return 'user@example.com';
        return schema.default || 'string';
      
      case 'number':
      case 'integer':
        return schema.default || 0;
      
      case 'boolean':
        return schema.default || false;
      
      default:
        return null;
    }
  };

  // 清除测试历史
  const clearTestHistory = () => {
    setTestResults([]);
    localStorage.removeItem('api_test_history');
  };

  return (
    <div className="api-tester">
      <div className="tester-header">
        <h2>🧪 API 接口测试器</h2>
        <p>交互式API接口测试工具，支持参数输入、认证和响应查看</p>
      </div>

      <div className="tester-content">
        {/* 左侧：端点选择和参数配置 */}
        <div className="tester-left">
          {/* 端点选择 */}
          <div className="endpoint-selector">
            <h3>选择接口</h3>
            <select 
              value={selectedEndpoint ? `${selectedEndpoint.method}:${selectedEndpoint.path}` : ''}
              onChange={(e) => {
                const [method, path] = e.target.value.split(':');
                const endpoint = endpoints.find(ep => ep.method === method && ep.path === path);
                setSelectedEndpoint(endpoint || null);
                setParameters({});
                setRequestBody('');
              }}
              className="endpoint-select"
            >
              <option value="">请选择API接口...</option>
              {endpoints.map(endpoint => (
                <option 
                  key={`${endpoint.method}:${endpoint.path}`}
                  value={`${endpoint.method}:${endpoint.path}`}
                >
                  {endpoint.method} {endpoint.path} - {endpoint.summary}
                </option>
              ))}
            </select>
          </div>

          {selectedEndpoint && (
            <>
              {/* 接口信息 */}
              <div className="endpoint-info">
                <div className={`method-badge method-${selectedEndpoint.method.toLowerCase()}`}>
                  {selectedEndpoint.method}
                </div>
                <div className="endpoint-path">{selectedEndpoint.path}</div>
                {selectedEndpoint.description && (
                  <div className="endpoint-description">{selectedEndpoint.description}</div>
                )}
              </div>

              {/* 认证配置 */}
              <div className="auth-section">
                <h3>🔐 认证配置</h3>
                <div className="form-group">
                  <label>Bearer Token:</label>
                  <input
                    type="password"
                    value={authToken}
                    onChange={(e) => saveAuthToken(e.target.value)}
                    placeholder="输入JWT令牌或API密钥"
                    className="auth-input"
                  />
                  <button 
                    onClick={() => setAuthToken('')}
                    className="clear-btn"
                  >
                    清除
                  </button>
                </div>
              </div>

              {/* 参数配置 */}
              {selectedEndpoint.parameters && selectedEndpoint.parameters.length > 0 && (
                <div className="parameters-section">
                  <h3>📝 参数配置</h3>
                  {selectedEndpoint.parameters.map(param => (
                    <div key={param.name} className="form-group">
                      <label>
                        {param.name}
                        {param.required && <span className="required">*</span>}
                        <span className="param-type">({param.in})</span>
                      </label>
                      {param.description && (
                        <div className="param-description">{param.description}</div>
                      )}
                      {param.schema.enum ? (
                        <select
                          value={parameters[param.name] || ''}
                          onChange={(e) => setParameters({
                            ...parameters,
                            [param.name]: e.target.value
                          })}
                          className="param-input"
                        >
                          <option value="">请选择...</option>
                          {param.schema.enum.map(value => (
                            <option key={value} value={value}>{value}</option>
                          ))}
                        </select>
                      ) : (
                        <input
                          type={param.schema.type === 'integer' || param.schema.type === 'number' ? 'number' : 'text'}
                          value={parameters[param.name] || param.schema.default || ''}
                          onChange={(e) => setParameters({
                            ...parameters,
                            [param.name]: e.target.value
                          })}
                          placeholder={`输入${param.name}`}
                          className="param-input"
                        />
                      )}
                    </div>
                  ))}
                </div>
              )}

              {/* 请求体配置 */}
              {['POST', 'PUT', 'PATCH'].includes(selectedEndpoint.method) && selectedEndpoint.requestBody && (
                <div className="request-body-section">
                  <h3>📄 请求体</h3>
                  <div className="request-body-controls">
                    <button 
                      onClick={generateExampleRequestBody}
                      className="generate-btn"
                    >
                      生成示例
                    </button>
                    <button 
                      onClick={() => setRequestBody('')}
                      className="clear-btn"
                    >
                      清空
                    </button>
                  </div>
                  <textarea
                    value={requestBody}
                    onChange={(e) => setRequestBody(e.target.value)}
                    placeholder="输入JSON请求体..."
                    className="request-body-input"
                    rows={10}
                  />
                </div>
              )}

              {/* 执行测试 */}
              <div className="execute-section">
                <button 
                  onClick={executeTest}
                  disabled={loading}
                  className="execute-btn"
                >
                  {loading ? '🔄 执行中...' : '🚀 执行测试'}
                </button>
              </div>
            </>
          )}
        </div>

        {/* 右侧：测试结果 */}
        <div className="tester-right">
          <div className="results-header">
            <h3>📊 测试结果</h3>
            {testResults.length > 0 && (
              <button onClick={clearTestHistory} className="clear-btn">
                清空历史
              </button>
            )}
          </div>

          {testResults.length === 0 ? (
            <div className="no-results">
              <div className="no-results-icon">🧪</div>
              <div className="no-results-text">暂无测试结果</div>
              <div className="no-results-description">选择接口并执行测试后，结果将显示在这里</div>
            </div>
          ) : (
            <div className="results-list">
              {testResults.map(result => (
                <div key={result.id} className="result-item">
                  <div className="result-header">
                    <div className={`status-badge status-${Math.floor(result.status / 100)}`}>
                      {result.status}
                    </div>
                    <div className="result-method">{result.method}</div>
                    <div className="result-time">{result.duration}ms</div>
                    <div className="result-timestamp">
                      {new Date(result.timestamp).toLocaleString()}
                    </div>
                  </div>
                  <div className="result-url">{result.url}</div>
                  {result.error && (
                    <div className="result-error">❌ {result.error}</div>
                  )}
                  <div className="result-data">
                    <pre>{JSON.stringify(result.data, null, 2)}</pre>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default ApiTester;