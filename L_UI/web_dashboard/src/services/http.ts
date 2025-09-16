/**
 * HTTP客户端配置
 * 基于axios的统一HTTP请求客户端，集成认证、拦截器、错误处理
 */

import axios, { AxiosInstance, AxiosRequestConfig, AxiosResponse } from 'axios'
import { ApiResponse } from '../types'

// API基础配置
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8001/api'
const REQUEST_TIMEOUT = 30000 // 30秒超时

// 创建axios实例
export const apiClient: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  timeout: REQUEST_TIMEOUT,
  headers: {
    'Content-Type': 'application/json',
  },
})

// ============= 请求拦截器 =============
apiClient.interceptors.request.use(
  (config: AxiosRequestConfig) => {
    // 添加认证头
    const token = localStorage.getItem('auth-token')
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`
    }
    
    // 添加请求ID用于追踪
    const requestId = generateRequestId()
    if (config.headers) {
      config.headers['X-Request-ID'] = requestId
    }
    
    // 记录请求日志 (开发模式)
    if (import.meta.env.DEV) {
      console.group(`🚀 API Request: ${config.method?.toUpperCase()} ${config.url}`)
      console.log('Headers:', config.headers)
      if (config.data) console.log('Data:', config.data)
      if (config.params) console.log('Params:', config.params)
      console.groupEnd()
    }
    
    return config
  },
  (error) => {
    console.error('Request interceptor error:', error)
    return Promise.reject(error)
  }
)

// ============= 响应拦截器 =============
apiClient.interceptors.response.use(
  (response: AxiosResponse<ApiResponse>) => {
    // 记录响应日志 (开发模式)
    if (import.meta.env.DEV) {
      console.group(`✅ API Response: ${response.config.method?.toUpperCase()} ${response.config.url}`)
      console.log('Status:', response.status)
      console.log('Data:', response.data)
      console.groupEnd()
    }
    
    // 检查业务状态码
    if (response.data && response.data.code !== 200) {
      const error = new BusinessError(
        response.data.message || '业务处理失败',
        response.data.code
      )
      return Promise.reject(error)
    }
    
    return response
  },
  (error) => {
    // 记录错误日志
    console.group('❌ API Error')
    console.error('Error:', error)
    if (error.response) {
      console.log('Response status:', error.response.status)
      console.log('Response data:', error.response.data)
    }
    console.groupEnd()
    
    // 处理不同类型的错误
    if (error.response) {
      const { status, data } = error.response
      
      switch (status) {
        case 401:
          // 未授权 - 清除token并重定向到登录页
          localStorage.removeItem('auth-token')
          window.location.href = '/login'
          return Promise.reject(new AuthError('登录已过期，请重新登录'))
          
        case 403:
          // 禁止访问
          return Promise.reject(new AuthError('没有权限访问该资源'))
          
        case 404:
          // 资源不存在
          return Promise.reject(new NotFoundError('请求的资源不存在'))
          
        case 422:
          // 参数验证错误
          const validationErrors = data?.errors || {}
          return Promise.reject(new ValidationError('参数验证失败', validationErrors))
          
        case 429:
          // 请求频率限制
          return Promise.reject(new RateLimitError('请求过于频繁，请稍后再试'))
          
        case 500:
        case 502:
        case 503:
        case 504:
          // 服务器错误
          return Promise.reject(new ServerError('服务器内部错误，请稍后再试'))
          
        default:
          return Promise.reject(new NetworkError(data?.message || '网络请求失败'))
      }
    } else if (error.request) {
      // 网络错误
      return Promise.reject(new NetworkError('网络连接失败，请检查网络设置'))
    } else {
      // 其他错误
      return Promise.reject(new Error(error.message || '未知错误'))
    }
  }
)

// ============= 自定义错误类 =============

export class BusinessError extends Error {
  constructor(message: string, public code: number) {
    super(message)
    this.name = 'BusinessError'
  }
}

export class AuthError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'AuthError'
  }
}

export class NotFoundError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'NotFoundError'
  }
}

export class ValidationError extends Error {
  constructor(message: string, public errors: Record<string, string[]>) {
    super(message)
    this.name = 'ValidationError'
  }
}

export class RateLimitError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'RateLimitError'
  }
}

export class ServerError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'ServerError'
  }
}

export class NetworkError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'NetworkError'
  }
}

// ============= 工具函数 =============

/**
 * 生成请求ID
 */
function generateRequestId(): string {
  return `req_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`
}

/**
 * 取消请求的工具函数
 */
export const createCancelToken = () => {
  return axios.CancelToken.source()
}

/**
 * 检查是否为取消请求错误
 */
export const isCancel = axios.isCancel

// ============= 请求快捷方法 =============

export const httpGet = <T = any>(url: string, config?: AxiosRequestConfig) => {
  return apiClient.get<ApiResponse<T>>(url, config)
}

export const httpPost = <T = any>(url: string, data?: any, config?: AxiosRequestConfig) => {
  return apiClient.post<ApiResponse<T>>(url, data, config)
}

export const httpPut = <T = any>(url: string, data?: any, config?: AxiosRequestConfig) => {
  return apiClient.put<ApiResponse<T>>(url, data, config)
}

export const httpPatch = <T = any>(url: string, data?: any, config?: AxiosRequestConfig) => {
  return apiClient.patch<ApiResponse<T>>(url, data, config)
}

export const httpDelete = <T = any>(url: string, config?: AxiosRequestConfig) => {
  return apiClient.delete<ApiResponse<T>>(url, config)
}

// ============= 文件上传工具 =============

/**
 * 上传文件
 */
export const uploadFile = (
  url: string, 
  file: File, 
  onProgress?: (progress: number) => void
) => {
  const formData = new FormData()
  formData.append('file', file)
  
  return apiClient.post(url, formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
    onUploadProgress: (progressEvent) => {
      if (onProgress && progressEvent.total) {
        const progress = Math.round((progressEvent.loaded * 100) / progressEvent.total)
        onProgress(progress)
      }
    },
  })
}

/**
 * 下载文件
 */
export const downloadFile = (url: string, filename?: string) => {
  return apiClient.get(url, {
    responseType: 'blob',
  }).then(response => {
    const blob = new Blob([response.data])
    const downloadUrl = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = downloadUrl
    link.download = filename || 'download'
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(downloadUrl)
  })
}