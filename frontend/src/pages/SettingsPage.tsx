import React, { useState, useEffect } from 'react';
import '../styles/pages/misc.css';
import { useAuth } from '../auth/AuthProvider';
import { UserManagementTab } from './settings/UserManagementTab';
import { aiScenarioApi } from '../services/aiScenarioApi';
import { AIProvider, AISettings } from '../types/models';
import { useI18n } from '../i18n';
import {
  PageHeader, Panel, Tabs, TabItem, EmptyState, Alert, Button, FormField, Input, FormActions,
} from '../components/ui';

/** Tên nhà cung cấp là tên sản phẩm (giữ nguyên); mô tả qua i18n `settings.ai.provider.<value>.desc`. */
const AI_PROVIDERS: { value: AIProvider; label?: string }[] = [
  { value: 'rule_based' },
  { value: 'claude', label: 'Claude (Anthropic)' },
  { value: 'gemini', label: 'Gemini 2.5 Flash (Google)' },
];

function AIGenerationTab() {
  const { t } = useI18n();
  const [provider, setProvider] = useState<AIProvider>('rule_based');
  const [claudeKey, setClaudeKey] = useState('');
  const [geminiKey, setGeminiKey] = useState('');
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    aiScenarioApi.getSettings().then(d => {
      const ai = d.aiGeneration;
      setProvider(ai.provider ?? 'rule_based');
      setClaudeKey(ai.claudeApiKey ?? '');
      setGeminiKey(ai.geminiApiKey ?? '');
    }).catch(() => {});
  }, []);

  const handleSave = async () => {
    setSaving(true); setError(''); setSaved(false);
    try {
      const payload: Partial<AISettings> = { provider };
      if (provider === 'claude')  payload.claudeApiKey = claudeKey;
      if (provider === 'gemini')  payload.geminiApiKey = geminiKey;
      await aiScenarioApi.saveSettings(payload);
      setSaved(true);
      setTimeout(() => setSaved(false), 3000);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setSaving(false);
    }
  };

  // KIEM TRA KHOA API (them 24/12 theo yeu cau nguoi dung). Truoc do giao dien
  // chi co nut Luu; khoa sai/het han/bi thu hoi deu luu duoc va bao thanh cong,
  // nguoi dung chi phat hien khi sinh kich ban that va that bai.
  // Gui ca khoa VUA GO (chua luu) de thu TRUOC khi luu.
  const [dangThu, setDangThu] = useState(false);
  const [ketQuaThu, setKetQuaThu] = useState<
    { ok: boolean; text: string } | null
  >(null);

  const handleTest = async () => {
    setDangThu(true); setKetQuaThu(null); setError('');
    try {
      const khoa = provider === 'claude' ? claudeKey
                 : provider === 'gemini' ? geminiKey : '';
      const r = await fetch('/api/settings/platform/ai-test', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ provider, apiKey: khoa }),
      });
      const d = await r.json();
      setKetQuaThu(
        d.ok
          ? { ok: true,
              text: d.ghi_chu
                ? `${d.nha_cung_cap}: ${d.ghi_chu}`
                : `${d.nha_cung_cap} — ${d.model} trả lời bình thường`
                  + (d.token_da_dung ? ` (${d.token_da_dung} token)` : '') }
          : { ok: false, text: d.ly_do || 'Không rõ lý do.' },
      );
    } catch (e) {
      setKetQuaThu({ ok: false, text: (e as Error).message });
    } finally {
      setDangThu(false);
    }
  };

  return (
    <div className="u-stack">
      <FormField label={t('settings.ai.provider')}>
        <div className="settings-providers" role="radiogroup">
          {AI_PROVIDERS.map(p => (
            <label key={p.value} className={`settings-provider ${provider === p.value ? 'is-selected' : ''}`.trim()}>
              <input
                type="radio"
                name="provider"
                value={p.value}
                checked={provider === p.value}
                onChange={() => setProvider(p.value)}
              />
              <div>
                <div className="settings-provider__name">{p.label ?? t(`settings.ai.provider.${p.value}`)}</div>
                <div className="settings-provider__desc">{t(`settings.ai.provider.${p.value}.desc`)}</div>
              </div>
            </label>
          ))}
        </div>
      </FormField>

      {provider === 'claude' && (
        <FormField label={t('settings.ai.claudeKey')} hint={t('settings.ai.keyHint')} className="settings-key" htmlFor="settings-claude-key">
          <Input
            id="settings-claude-key"
            type="password"
            mono
            value={claudeKey}
            onChange={e => setClaudeKey(e.target.value)}
            placeholder="sk-ant-..."
            autoComplete="off"
          />
        </FormField>
      )}

      {provider === 'gemini' && (
        <FormField label={t('settings.ai.geminiKey')} hint={t('settings.ai.keyHint')} className="settings-key" htmlFor="settings-gemini-key">
          <Input
            id="settings-gemini-key"
            type="password"
            mono
            value={geminiKey}
            onChange={e => setGeminiKey(e.target.value)}
            placeholder="AIza..."
            autoComplete="off"
          />
        </FormField>
      )}

      {error && <Alert tone="danger">{error}</Alert>}
      {saved && <Alert tone="success">{t('settings.ai.saved')}</Alert>}
      {ketQuaThu && (
        <Alert tone={ketQuaThu.ok ? 'success' : 'danger'}>
          {ketQuaThu.ok ? '✔ Khoá hoạt động — ' : '✖ Khoá không dùng được — '}
          {ketQuaThu.text}
        </Alert>
      )}

      <FormActions>
        <Button variant="primary" onClick={handleSave} disabled={saving || dangThu} loading={saving}>
          {saving ? t('settings.ai.saving') : t('common.save')}
        </Button>
        <Button variant="default" onClick={handleTest} disabled={saving || dangThu} loading={dangThu}>
          {dangThu ? 'Đang kiểm tra…' : 'Kiểm tra khoá'}
        </Button>
      </FormActions>
    </div>
  );
}

const SettingsPage = () => {
  const { t } = useI18n();
  const { hasPermission, isLoading } = useAuth();
  const [activeTab, setActiveTab] = useState('system');

  // Cùng điều kiện với PermissionGate: ẩn khi đang tải quyền hoặc không có quyền.
  const canSee = (permission: string) => !isLoading && hasPermission(permission);

  const tabs: TabItem[] = [
    { id: 'system', label: t('settings.tab.system'), icon: 'fa-sliders' },
    ...(canSee('users.read') ? [{ id: 'users', label: t('settings.tab.users'), icon: 'fa-users' }] : []),
    ...(canSee('scenarios.write') ? [{ id: 'ai', label: t('settings.tab.ai'), icon: 'fa-wand-magic-sparkles' }] : []),
  ];

  const panelTitle = tabs.find(tab => tab.id === activeTab)?.label ?? t('settings.tab.system');

  return (
    <div className="fts-page">
      <PageHeader title={t('settings.title')} description={t('settings.description')} />

      <div className="ui-split ui-split--narrow">
        <Panel flush>
          <Tabs vertical items={tabs} value={activeTab} onChange={setActiveTab} />
        </Panel>

        <Panel title={panelTitle} fill>
          {activeTab === 'system' && (
            <EmptyState title={t('settings.system.empty')} description={t('settings.system.emptyHint')} />
          )}

          {activeTab === 'users' && canSee('users.read') && <UserManagementTab />}

          {activeTab === 'ai' && canSee('scenarios.write') && <AIGenerationTab />}
        </Panel>
      </div>
    </div>
  );
};

export default SettingsPage;
