import React, { useState, useEffect } from 'react';
import { studyApi } from '../services/studyApi';
import { Study, StudyType, StudyStatus } from '../types/models';
import { useI18n } from '../i18n';
import { formatDateTime } from '../utils/format';
import {
  PageHeader, Toolbar, Panel, StatusBadge, EmptyState, LoadingState, Alert, Button, DefinitionList,
  FormField, Input, Select, Textarea, Checkbox, FormGrid, FormActions,
} from '../components/ui';

const STUDY_TYPES: StudyType[] = ['capacity', 'safety', 'atfm', 'procedure', 'airspace', 'other'];
const STUDY_STATUSES: StudyStatus[] = ['draft', 'in_analysis', 'review', 'completed', 'archived'];

const StudiesPage = () => {
  const { t, language } = useI18n();
  const [studies, setStudies] = useState<Study[]>([]);
  const [selectedStudy, setSelectedStudy] = useState<Study | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [isEditing, setIsEditing] = useState(false);
  const [formData, setFormData] = useState<Partial<Study>>({});
  const [filterType, setFilterType] = useState<string>('');
  const [filterStatus, setFilterStatus] = useState<string>('');
  const [includeArchived, setIncludeArchived] = useState(false);

  const fetchStudies = () => {
    setLoading(true);
    setError('');
    studyApi.getStudies({ type: filterType, status: filterStatus, includeArchived })
      .then(data => {
        setStudies(data);
        if (selectedStudy) {
          const updated = data.find(s => s.id === selectedStudy.id);
          setSelectedStudy(updated || null);
        }
      })
      .catch(err => setError(err.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchStudies();
  }, [filterType, filterStatus, includeArchived]);

  const handleSave = () => {
    if (selectedStudy?.id) {
      studyApi.updateStudy(selectedStudy.id, formData)
        .then(() => {
          setIsEditing(false);
          fetchStudies();
        })
        .catch(err => alert(err.message));
    } else {
      studyApi.createStudy(formData)
        .then(() => {
          setIsEditing(false);
          fetchStudies();
        })
        .catch(err => alert(err.message));
    }
  };

  const handleArchive = (id: string) => {
    if (window.confirm(t('studies.archiveConfirm'))) {
      studyApi.archiveStudy(id)
        .then(() => fetchStudies())
        .catch(err => alert(err.message));
    }
  };

  const fmt = (iso?: string | null) => formatDateTime(iso, language);

  const renderForm = () => (
    <FormGrid>
      <FormField label={t('studies.field.name')} required className="is-span-2">
        <Input value={formData.name || ''} onChange={e => setFormData({ ...formData, name: e.target.value })} />
      </FormField>
      <FormField label={t('common.type')}>
        <Select value={formData.type || 'capacity'} onChange={e => setFormData({ ...formData, type: e.target.value as StudyType })}>
          {STUDY_TYPES.map(k => <option key={k} value={k}>{t(`studyType.${k}`)}</option>)}
        </Select>
      </FormField>
      <FormField label={t('common.status')}>
        <Select value={formData.status || 'draft'} onChange={e => setFormData({ ...formData, status: e.target.value as StudyStatus })}>
          {STUDY_STATUSES.map(k => <option key={k} value={k}>{t(`status.${k}`)}</option>)}
        </Select>
      </FormField>
      <FormField label={t('studies.field.area')} required hint={t('studies.field.areaHint')}>
        <Input value={formData.area || ''} onChange={e => setFormData({ ...formData, area: e.target.value })} />
      </FormField>
      <FormField label={t('common.owner')} required>
        <Input value={formData.owner || ''} onChange={e => setFormData({ ...formData, owner: e.target.value })} />
      </FormField>
      <FormField label={t('studies.field.objective')} required className="is-span-2">
        <Input value={formData.objective || ''} onChange={e => setFormData({ ...formData, objective: e.target.value })} />
      </FormField>
      <FormField label={t('studies.field.airac')}>
        <Input mono value={formData.airacCycle || ''} onChange={e => setFormData({ ...formData, airacCycle: e.target.value })} />
      </FormField>
      <FormField label={t('studies.field.aixmDataset')}>
        <Input mono value={formData.aixmDatasetId || ''} onChange={e => setFormData({ ...formData, aixmDatasetId: e.target.value })} />
      </FormField>
      <FormField label={t('common.description')} className="is-span-2">
        <Textarea value={formData.description || ''} onChange={e => setFormData({ ...formData, description: e.target.value })} rows={4} />
      </FormField>
      <FormActions className="is-span-2">
        <Button variant="primary" onClick={handleSave}>{t('common.save')}</Button>
        <Button onClick={() => { setIsEditing(false); if (!selectedStudy) setSelectedStudy(null); }}>{t('common.cancel')}</Button>
      </FormActions>
    </FormGrid>
  );

  const renderDetails = (study: Study) => (
    <DefinitionList
      items={[
        { label: t('common.type'), value: t(`studyType.${study.type}`) },
        { label: t('common.status'), value: <StatusBadge status={study.status} /> },
        { label: t('common.owner'), value: study.owner },
        { label: t('studies.field.area'), value: study.area },
        { label: t('studies.field.objective'), value: study.objective, span2: true },
        { label: t('common.description'), value: study.description, span2: true },
        { label: t('studies.field.aixmDataset'), value: study.aixmDatasetId, mono: true },
        { label: t('studies.field.airac'), value: study.airacCycle, mono: true },
        { label: t('common.createdAt'), value: fmt(study.createdAt) },
        { label: t('common.updatedAt'), value: fmt(study.updatedAt) },
      ]}
    />
  );

  const detailTitle = isEditing
    ? (selectedStudy ? t('studies.editTitle') : t('studies.createTitle'))
    : (selectedStudy ? selectedStudy.name : t('common.details'));

  const detailActions = !isEditing && selectedStudy ? (
    <>
      <Button size="sm" icon="fa-pen" onClick={() => { setFormData(selectedStudy); setIsEditing(true); }}>
        {t('common.edit')}
      </Button>
      {selectedStudy.status !== 'archived' && (
        <Button size="sm" variant="danger" icon="fa-box-archive" onClick={() => handleArchive(selectedStudy.id)}>
          {t('common.archive')}
        </Button>
      )}
    </>
  ) : undefined;

  return (
    <div className="fts-page">
      <PageHeader
        title={t('studies.title')}
        description={t('studies.description')}
        actions={(
          <Button variant="primary" icon="fa-plus" onClick={() => { setSelectedStudy(null); setFormData({}); setIsEditing(true); }}>
            {t('studies.create')}
          </Button>
        )}
      />

      <Toolbar>
        <Toolbar.Group label={t('common.type')}>
          <Select size="sm" value={filterType} onChange={e => setFilterType(e.target.value)}>
            <option value="">{t('common.all')}</option>
            {STUDY_TYPES.map(k => <option key={k} value={k}>{t(`studyType.${k}`)}</option>)}
          </Select>
        </Toolbar.Group>
        <Toolbar.Group label={t('common.status')}>
          <Select size="sm" value={filterStatus} onChange={e => setFilterStatus(e.target.value)}>
            <option value="">{t('common.all')}</option>
            {STUDY_STATUSES.map(k => <option key={k} value={k}>{t(`status.${k}`)}</option>)}
          </Select>
        </Toolbar.Group>
        <Checkbox label={t('common.includeArchived')} checked={includeArchived} onChange={e => setIncludeArchived(e.target.checked)} />
      </Toolbar>

      {error && <Alert tone="danger">{error}</Alert>}

      <div className="ui-split">
        <Panel title={t('studies.list')} flush fill scroll>
          {loading && <LoadingState />}
          {!loading && studies.length === 0 && <EmptyState compact title={t('studies.empty')} />}
          {!loading && studies.length > 0 && (
            <div className="ui-list">
              {studies.map(study => (
                <button
                  key={study.id}
                  type="button"
                  className={`ui-list__item ${selectedStudy?.id === study.id ? 'is-selected' : ''}`.trim()}
                  onClick={() => { setSelectedStudy(study); setIsEditing(false); }}
                >
                  <div className="ui-list__title">
                    <span className="u-truncate">{study.name}</span>
                    <StatusBadge status={study.status} />
                  </div>
                  <div className="ui-list__meta">
                    <span className="u-truncate">{t(`studyType.${study.type}`)}{study.area ? ` • ${study.area}` : ''}</span>
                  </div>
                </button>
              ))}
            </div>
          )}
        </Panel>

        <Panel title={detailTitle} actions={detailActions} fill scroll>
          {isEditing
            ? renderForm()
            : selectedStudy
              ? renderDetails(selectedStudy)
              : <EmptyState title={t('common.selectToView')} />}
        </Panel>
      </div>
    </div>
  );
};

export default StudiesPage;
