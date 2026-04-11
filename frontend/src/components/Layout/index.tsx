import { Outlet, Link, useLocation } from 'react-router-dom';
import { Layout as AntLayout, Menu } from 'antd';
import {
  UnorderedListOutlined,
  ApartmentOutlined,
  HistoryOutlined,
  CodeSandboxOutlined,
  ClockCircleOutlined,
  BellOutlined,
} from '@ant-design/icons';

const { Header, Content, Sider } = AntLayout;

const navItems = [
  { key: '/tasks', icon: <UnorderedListOutlined />, label: 'Tasks', path: '/tasks' },
  { key: '/workflows', icon: <ApartmentOutlined />, label: 'Workflows', path: '/workflows' },
  { key: '/history', icon: <HistoryOutlined />, label: 'History', path: '/history' },
  { key: '/code', icon: <CodeSandboxOutlined />, label: 'Code', path: '/code' },
  { key: '/schedules', icon: <ClockCircleOutlined />, label: 'Schedules', path: '/schedules' },
  { key: '/alerts', icon: <BellOutlined />, label: 'Alerts', path: '/alerts' },
];

function Layout() {
  const location = useLocation();

  return (
    <AntLayout style={{ minHeight: '100vh' }}>
      <Header style={{ display: 'flex', alignItems: 'center', background: '#001529' }}>
        <div style={{ color: 'white', fontSize: '18px', fontWeight: 'bold' }}>
          Spark Task Management
        </div>
      </Header>
      <AntLayout>
        <Sider width={200} style={{ background: '#fff' }}>
          <Menu
            mode="inline"
            selectedKeys={[location.pathname]}
            style={{ height: '100%', borderRight: 0 }}
            items={navItems.map(item => ({
              key: item.key,
              icon: item.icon,
              label: <Link to={item.path}>{item.label}</Link>,
            }))}
          />
        </Sider>
        <Content style={{ padding: '24px', background: '#f0f2f5', minHeight: '280px' }}>
          <Outlet />
        </Content>
      </AntLayout>
    </AntLayout>
  );
}

export default Layout;