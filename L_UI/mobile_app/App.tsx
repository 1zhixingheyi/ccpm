/**
 * 量化交易系统移动端主应用
 * 
 * 功能特性:
 * - 实时行情监控
 * - 移动端交易下单
 * - 持仓和策略管理
 * - 推送通知服务
 */

import React, { useEffect } from 'react';
import { NavigationContainer } from '@react-navigation/native';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { StatusBar, Platform } from 'react-native';
import Icon from 'react-native-vector-icons/MaterialIcons';

// 屏幕组件
import HomeScreen from './src/screens/HomeScreen';
import TradingScreen from './src/screens/TradingScreen';
import PortfolioScreen from './src/screens/PortfolioScreen';
import SettingsScreen from './src/screens/SettingsScreen';

// 服务
import { initializeApp } from './src/services/AppService';
import { setupPushNotifications } from './src/services/NotificationService';

const Tab = createBottomTabNavigator();

/**
 * 主应用组件
 */
const App: React.FC = () => {
  useEffect(() => {
    // 初始化应用
    initializeApp();
    
    // 设置推送通知
    setupPushNotifications();
  }, []);

  return (
    <>
      <StatusBar 
        barStyle="dark-content" 
        backgroundColor="#ffffff"
        translucent={Platform.OS === 'android'}
      />
      <NavigationContainer>
        <Tab.Navigator
          screenOptions={({ route }) => ({
            tabBarIcon: ({ focused, color, size }) => {
              let iconName: string;

              switch (route.name) {
                case '行情':
                  iconName = 'trending-up';
                  break;
                case '交易':
                  iconName = 'swap-horiz';
                  break;
                case '持仓':
                  iconName = 'account-balance';
                  break;
                case '设置':
                  iconName = 'settings';
                  break;
                default:
                  iconName = 'help';
              }

              return <Icon name={iconName} size={size} color={color} />;
            },
            tabBarActiveTintColor: '#1890ff',
            tabBarInactiveTintColor: '#666666',
            tabBarStyle: {
              backgroundColor: '#ffffff',
              borderTopWidth: 1,
              borderTopColor: '#f0f0f0',
              paddingTop: 5,
              paddingBottom: Platform.OS === 'ios' ? 20 : 10,
              height: Platform.OS === 'ios' ? 85 : 65,
            },
            headerStyle: {
              backgroundColor: '#1890ff',
            },
            headerTintColor: '#ffffff',
            headerTitleStyle: {
              fontWeight: 'bold',
              fontSize: 18,
            },
          })}
        >
          <Tab.Screen 
            name="行情" 
            component={HomeScreen}
            options={{
              title: '实时行情',
            }}
          />
          <Tab.Screen 
            name="交易" 
            component={TradingScreen}
            options={{
              title: '交易下单',
            }}
          />
          <Tab.Screen 
            name="持仓" 
            component={PortfolioScreen}
            options={{
              title: '我的持仓',
            }}
          />
          <Tab.Screen 
            name="设置" 
            component={SettingsScreen}
            options={{
              title: '系统设置',
            }}
          />
        </Tab.Navigator>
      </NavigationContainer>
    </>
  );
};

export default App;