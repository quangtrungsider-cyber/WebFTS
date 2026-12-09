import React from 'react';
import { useI18n } from '../i18n';
import { Tabs } from './ui';

const TABS: { path: string; key: string }[] = [
  { path: '/scenarios/airports', key: 'nav.scenariosAirports' },
  { path: '/scenarios/sectors', key: 'nav.scenariosSectors' },
  { path: '/scenarios/airways', key: 'nav.scenariosAirways' },
  { path: '/scenarios/waypoints', key: 'nav.scenariosWaypoints' },
  { path: '/scenarios/routes', key: 'nav.scenariosRoutes' },
  { path: '/scenarios/traffic-demand', key: 'nav.scenariosTrafficDemand' },
  { path: '/scenarios/constraints', key: 'nav.scenariosConstraints' },
  { path: '/scenarios/rules', key: 'nav.scenariosRules' },
  { path: '/scenarios/weather', key: 'nav.scenariosWeather' },
  { path: '/scenarios/bada', key: 'nav.scenariosBada' },
];

/** Thanh tab ngang giữa các trang dữ liệu kịch bản (Sân bay, Phân khu, …) —
 * chuyển thẳng giữa các nhóm dữ liệu mà không cần quay lại sidebar. */
const ScenarioDataTabs: React.FC = () => {
  const { t } = useI18n();
  return <Tabs items={TABS.map(tab => ({ id: tab.path, to: tab.path, label: t(tab.key) }))} />;
};

export default ScenarioDataTabs;
