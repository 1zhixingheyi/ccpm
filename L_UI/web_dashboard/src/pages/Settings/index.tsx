import React from 'react'
import { Card, Tabs, Form, Input, Select, Switch, Button, Space, Divider, message } from 'antd'
import { SettingOutlined, UserOutlined, SecurityScanOutlined, BellOutlined } from '@ant-design/icons'

const { TabPane } = Tabs

export const Settings: React.FC = () => {
  const [form] = Form.useForm()

  const handleSave = () => {
    form.validateFields()
      .then(values => {
        console.log('保存设置:', values)
        message.success('设置已保存')
      })
      .catch(errorInfo => {
        console.log('验证失败:', errorInfo)
      })
  }

  return (
    <div style={{ padding: '24px', backgroundColor: '#f5f5f5', minHeight: '100vh' }}>
      <Card>
        <Tabs defaultActiveKey="general" tabPosition="left">
          <TabPane tab={<span><SettingOutlined />常规设置</span>} key="general">
            <Form form={form} layout="vertical" style={{ maxWidth: 600 }}>
              <Form.Item label="系统语言" name="language">
                <Select defaultValue="zh-CN">
                  <Select.Option value="zh-CN">简体中文</Select.Option>
                  <Select.Option value="en-US">English</Select.Option>
                </Select>
              </Form.Item>
              
              <Form.Item label="时区设置" name="timezone">
                <Select defaultValue="Asia/Shanghai">
                  <Select.Option value="Asia/Shanghai">上海 (GMT+8)</Select.Option>
                  <Select.Option value="America/New_York">纽约 (GMT-5)</Select.Option>
                </Select>
              </Form.Item>
              
              <Form.Item label="默认页面" name="defaultPage">
                <Select defaultValue="/dashboard">
                  <Select.Option value="/dashboard">仪表盘</Select.Option>
                  <Select.Option value="/strategy">策略监控</Select.Option>
                  <Select.Option value="/portfolio">持仓管理</Select.Option>
                </Select>
              </Form.Item>
            </Form>
          </TabPane>
          
          <TabPane tab={<span><UserOutlined />账户设置</span>} key="account">
            <Form layout="vertical" style={{ maxWidth: 600 }}>
              <Form.Item label="用户名" name="username">
                <Input placeholder="请输入用户名" disabled />
              </Form.Item>
              
              <Form.Item label="邮箱" name="email">
                <Input placeholder="请输入邮箱地址" />
              </Form.Item>
              
              <Form.Item label="显示名称" name="displayName">
                <Input placeholder="请输入显示名称" />
              </Form.Item>
              
              <Divider />
              
              <Form.Item label="修改密码" name="changePassword">
                <Button type="primary" ghost>修改密码</Button>
              </Form.Item>
            </Form>
          </TabPane>
          
          <TabPane tab={<span><SecurityScanOutlined />安全设置</span>} key="security">
            <Form layout="vertical" style={{ maxWidth: 600 }}>
              <Form.Item label="登录安全">
                <Space direction="vertical" style={{ width: '100%' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span>双因子认证</span>
                    <Switch />
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span>登录提醒</span>
                    <Switch defaultChecked />
                  </div>
                </Space>
              </Form.Item>
              
              <Form.Item label="交易安全">
                <Space direction="vertical" style={{ width: '100%' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span>交易确认</span>
                    <Switch defaultChecked />
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span>风险警告</span>
                    <Switch defaultChecked />
                  </div>
                </Space>
              </Form.Item>
            </Form>
          </TabPane>
          
          <TabPane tab={<span><BellOutlined />通知设置</span>} key="notifications">
            <Form layout="vertical" style={{ maxWidth: 600 }}>
              <Form.Item label="系统通知">
                <Space direction="vertical" style={{ width: '100%' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span>价格警报</span>
                    <Switch defaultChecked />
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span>交易确认通知</span>
                    <Switch defaultChecked />
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span>系统维护通知</span>
                    <Switch defaultChecked />
                  </div>
                </Space>
              </Form.Item>
              
              <Form.Item label="邮件通知" name="emailNotifications">
                <Input placeholder="邮件地址" />
              </Form.Item>
              
              <Form.Item label="短信通知" name="smsNotifications">
                <Input placeholder="手机号码" />
              </Form.Item>
            </Form>
          </TabPane>
        </Tabs>
        
        <Divider />
        
        <Space>
          <Button type="primary" onClick={handleSave}>
            保存设置
          </Button>
          <Button>重置</Button>
        </Space>
      </Card>
    </div>
  )
}

export default Settings