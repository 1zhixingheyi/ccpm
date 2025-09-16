/**
 * 主布局组件
 * 量化交易系统的核心布局，包含侧边导航、顶部栏、内容区域
 */

import React, { useState } from 'react'
import { Layout, Menu, Avatar, Dropdown, Badge, Button } from 'antd'
import type { MenuProps } from 'antd'
import { 
  DashboardOutlined,
  TrophyOutlined,
  PieChartOutlined,
  SafetyOutlined,
  SettingOutlined,
  UserOutlined,
  LogoutOutlined,
  BellOutlined,
  MenuFoldOutlined,
  MenuUnfoldOutlined,
  FullscreenOutlined,
  FullscreenExitOutlined
} from '@ant-design/icons'
import { useNavigate, useLocation } from 'react-router-dom'
import { useAuthStore } from '../../stores/auth'
import { useTradingStore } from '../../stores/trading'
import './MainLayout.css'

const { Header, Sider, Content } = Layout

interface MainLayoutProps {
  children: React.ReactNode
}

export const MainLayout: React.FC<MainLayoutProps> = ({ children }) => {
  const [collapsed, setCollapsed] = useState(false)
  const [isFullscreen, setIsFullscreen] = useState(false)
  const navigate = useNavigate()
  const location = useLocation()
  
  const { user, logout } = useAuthStore()
  const { totalPnl, totalPnlPercent } = useTradingStore()

  // 侧边栏菜单配置
  const menuItems: MenuProps['items'] = [
    {
      key: '/dashboard',
      icon: <DashboardOutlined />,
      label: '交易看板',
    },
    {
      key: '/strategy',
      icon: <TrophyOutlined />,
      label: '策略管理',
    },
    {
      key: '/portfolio',
      icon: <PieChartOutlined />,
      label: '组合管理',
    },
    {
      key: '/risk',
      icon: <SafetyOutlined />,
      label: '风险监控',
    },
    {
      key: '/settings',
      icon: <SettingOutlined />,
      label: '系统设置',
    },
  ]

  // 用户下拉菜单
  const userMenuItems: MenuProps['items'] = [
    {
      key: 'profile',
      icon: <UserOutlined />,
      label: '个人资料',
    },
    {
      key: 'divider',
      type: 'divider',
    },
    {
      key: 'logout',
      icon: <LogoutOutlined />,
      label: '退出登录',
      onClick: () => {
        logout()
        navigate('/login')
      },
    },
  ]

  // 菜单点击处理
  const handleMenuClick: MenuProps['onClick'] = ({ key }) => {
    navigate(key)
  }

  // 全屏切换
  const toggleFullscreen = () => {
    if (!document.fullscreenElement) {
      document.documentElement.requestFullscreen()
      setIsFullscreen(true)
    } else {
      document.exitFullscreen()
      setIsFullscreen(false)
    }
  }

  // 盈亏颜色
  const getPnlColor = (pnl: number) => {
    if (pnl > 0) return '#f5222d' // 红色表示盈利
    if (pnl < 0) return '#52c41a' // 绿色表示亏损
    return '#8c8c8c' // 灰色表示持平
  }

  return (
    <Layout className="main-layout">
      {/* 侧边栏 */}
      <Sider 
        trigger={null} 
        collapsible 
        collapsed={collapsed}
        width={240}
        className="main-sider"
      >
        {/* Logo区域 */}
        <div className="logo-container">
          <div className="logo">
            {collapsed ? '量化' : '量化交易系统'}
          </div>
        </div>
        
        {/* 导航菜单 */}
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[location.pathname]}
          items={menuItems}
          onClick={handleMenuClick}
          className="main-menu"
        />
        
        {/* 底部信息 */}
        {!collapsed && (
          <div className="sider-footer">
            <div className="pnl-info">
              <div className="pnl-label">今日盈亏</div>
              <div 
                className="pnl-value"
                style={{ color: getPnlColor(totalPnl) }}
              >
                ¥{totalPnl.toLocaleString()}
              </div>
              <div 
                className="pnl-percent"
                style={{ color: getPnlColor(totalPnl) }}
              >
                {totalPnlPercent >= 0 ? '+' : ''}{totalPnlPercent.toFixed(2)}%
              </div>
            </div>
          </div>
        )}
      </Sider>
      
      {/* 主内容区 */}
      <Layout className="main-content-layout">
        {/* 顶部栏 */}
        <Header className="main-header">
          <div className="header-left">
            {/* 折叠按钮 */}
            <Button
              type="text"
              icon={collapsed ? <MenuUnfoldOutlined /> : <MenuFoldOutlined />}
              onClick={() => setCollapsed(!collapsed)}
              className="collapse-btn"
            />
            
            {/* 页面标题 */}
            <div className="page-title">
              {menuItems.find(item => item?.key === location.pathname)?.label || '量化交易系统'}
            </div>
          </div>
          
          <div className="header-right">
            {/* 实时市场状态 */}
            <div className="market-status">
              <span className="status-dot status-active"></span>
              <span>市场开放</span>
            </div>
            
            {/* 全屏切换 */}
            <Button
              type="text"
              icon={isFullscreen ? <FullscreenExitOutlined /> : <FullscreenOutlined />}
              onClick={toggleFullscreen}
              className="action-btn"
            />
            
            {/* 通知 */}
            <Badge count={5} size="small">
              <Button
                type="text"
                icon={<BellOutlined />}
                className="action-btn"
              />
            </Badge>
            
            {/* 用户信息 */}
            <Dropdown menu={{ items: userMenuItems }} placement="bottomRight">
              <div className="user-info">
                <Avatar 
                  size="small" 
                  icon={<UserOutlined />} 
                  src={user?.avatar}
                />
                <span className="username">{user?.fullName || user?.username}</span>
              </div>
            </Dropdown>
          </div>
        </Header>
        
        {/* 内容区域 */}
        <Content className="main-content">
          {children}
        </Content>
      </Layout>
    </Layout>
  )
}