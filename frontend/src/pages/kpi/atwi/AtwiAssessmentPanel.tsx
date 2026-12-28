/* Màn hình "Đánh giá nhiều ngày" — 46 cơ sở, khớp bản báo cáo Word
 * (`docs/ATWI_ASSESSMENT_THANG11.md`).
 *
 * Trước bản này giao diện KHÔNG có màn hình nào cho kết quả đó: trang ATWI chỉ
 * có quản trị mô hình và đánh giá MỘT bản ghi mô phỏng, nên người đọc báo cáo
 * không có cách nào tra lại con số trên web.
 *
 * Mọi con số lấy từ `GET /api/atwi/assessment/thang11`, máy chủ đọc thẳng
 * `bao_cao_atwi_thang11.tinh()` — đúng hàm đã sinh ra bản in. Thành phần này
 * KHÔNG tính lại chỉ số nào, chỉ phân nhóm và định dạng. */
import React, { useEffect, useMemo, useState } from 'react';
import {
  Alert, Button, EmptyState, LoadingState, Panel, Stat, StatRow, Toolbar,
} from '../../../components/ui';
import { useI18n } from '../../../i18n';
import { atwiApi } from '../../../services/atwiApi';
import type { AtwiAssessment, AtwiAssessmentUnit } from '../../../types/atwi';
import {
  coNguyCap, nhanhCua, nhomAcc, nhomNhanh, nhomSanBayTheoBienChe, soNguyenVn, soVn,
  type AtwiUnitGroup,
} from './atwiAssessment';
import AtwiThreeGroups from './AtwiThreeGroups';
import AtwiRankingTable from './AtwiRankingTable';
import AtwiHeatmap from './AtwiHeatmap';
import AtwiDistribution from './AtwiDistribution';
import AtwiDailyTrend from './AtwiDailyTrend';

/** Phạm vi cơ sở đang xem. Mặc định mở ở ACC vì nút nghẽn nằm ở kiểm soát
 *  đường dài chứ không nằm ở sân bay — phân khu căng nhất gấp 2,1 lần sân bay
 *  căng nhất về tải thường xuyên. */
type PhamVi = 'acc' | 'san_bay' | 'nhanh';

export const AtwiAssessmentPanel: React.FC = () => {
  const { t } = useI18n();
  const tf = (key: string, vars: Record<string, string | number>): string =>
    Object.entries(vars).reduce((s, [k, v]) => s.split(`{${k}}`).join(String(v)), t(key));

  const [data, setData] = useState<AtwiAssessment | null>(null);
  const [loading, setLoading] = useState(true);
  const [loi, setLoi] = useState<string | null>(null);
  const [phamVi, setPhamVi] = useState<PhamVi>('acc');
  const [moCanhBao, setMoCanhBao] = useState(false);

  useEffect(() => {
    let huy = false;
    setLoading(true);
    setLoi(null);
    atwiApi.getAtwiAssessment()
      .then(d => { if (!huy) setData(d); })
      .catch(e => { if (!huy) setLoi(e?.message || String(e)); })
      .finally(() => { if (!huy) setLoading(false); });
    return () => { huy = true; };
  }, []);

  const dsNhanh = useMemo(() => (data ? nhomNhanh(data) : []), [data]);
  const dsAcc = useMemo(() => (data ? nhomAcc(data) : []), [data]);

  const nhomHienTai: AtwiUnitGroup[] = useMemo(() => {
    if (!data) return [];
    if (phamVi === 'acc') {
      return [{
        id: 'acc', nhan: tf('atwi.as.group.acc', { n: dsAcc.length }),
        ghiChu: t('atwi.as.group.accNote'), rows: dsAcc,
      }];
    }
    if (phamVi === 'nhanh') {
      return [{
        id: 'nhanh', nhan: tf('atwi.as.group.branches', { n: dsNhanh.length }),
        ghiChu: t('atwi.as.group.branchesNote'), rows: dsNhanh,
      }];
    }
    return nhomSanBayTheoBienChe(data, (ksvkl, soSan) =>
      tf('atwi.as.group.staffing', { ksvkl: String(ksvkl).padStart(2, '0'), n: soSan }));
  }, [data, phamVi, dsAcc, dsNhanh, t]);

  /** Danh sách cơ sở cho nhiệt đồ / phân bố / diễn biến, theo phạm vi đang xem.
   *  Dòng gộp `<ICAO>` của sân bay có tách nhánh bị loại — nó KHÔNG phải đơn vị
   *  lá, giữ lại sẽ cộng trùng với hai nhánh của chính nó. */
  const dsBieuDo: AtwiAssessmentUnit[] | undefined = useMemo(() => {
    if (!data) return undefined;
    if (phamVi === 'acc') return dsAcc;
    if (phamVi === 'nhanh') return dsNhanh;
    return data.don_vi.filter(u => u.loai === 'san_bay' && !u.co_nhanh);
  }, [data, phamVi, dsAcc, dsNhanh]);

  if (loading) return <LoadingState text={t('atwi.as.loading')} />;

  if (loi) {
    return (
      <Alert tone="danger" title={t('atwi.as.loadErrorTitle')}>
        <div className="u-flex-col u-gap-1">
          <span>{loi}</span>
          <span className="u-sm u-muted">{t('atwi.as.loadErrorHint')}</span>
        </div>
      </Alert>
    );
  }

  if (!data || !data.don_vi.length) {
    return <EmptyState title={t('atwi.as.empty')} description={t('atwi.as.emptyHint')} />;
  }

  const m = data.meta;
  // Sân bay có tách nhánh TWR/APP: dòng gộp của chúng bị loại khỏi ba biểu đồ.
  const dsCoNhanh = phamVi === 'san_bay' ? data.don_vi.filter(u => u.co_nhanh) : [];
  const thieuODoThi = dsCoNhanh.length;
  const soNguyCap = data.don_vi.filter(u => !u.co_nhanh && coNguyCap(u)).length;
  const soDonLe = data.don_vi.filter(u => u.dinh_don_le).length;
  const soThieuHut = data.don_vi.filter(u => (u.thieu_hut_vi_tri ?? 0) > 0).length;
  const soKhongDo = data.don_vi.filter(u => u.mean === null).length;

  return (
    <div className="u-stack">
      {/* Mô hình chưa được phê duyệt cho KPI — phải nói trước mọi con số. */}
      {!m.mo_hinh?.approvedForKpi && (
        <Alert tone="warning" title={t('atwi.as.notKpiTitle')}>
          {tf('atwi.as.notKpi', {
            model: m.mo_hinh?.id || '—',
            version: m.mo_hinh?.version || '—',
            status: m.mo_hinh?.status || '—',
          })}
        </Alert>
      )}

      <Panel
        title={t('atwi.as.scopeTitle')}
        subtitle={tf('atwi.as.scopeSubtitle', {
          label: m.nhan_ky || '—',
          units: soNguyenVn(m.so_don_vi),
          leaves: soNguyenVn(m.so_don_vi_la),
        })}
        icon="fa-circle-info"
      >
        <StatRow>
          <Stat label={t('atwi.as.stat.days')} value={soNguyenVn(m.so_ngay)}
            hint={m.ds_ngay.length ? `${m.ds_ngay[0]} → ${m.ds_ngay[m.ds_ngay.length - 1]}` : undefined} />
          <Stat label={t('atwi.as.stat.units')} value={soNguyenVn(m.so_don_vi)}
            hint={tf('atwi.as.stat.unitsHint', { leaves: soNguyenVn(m.so_don_vi_la) })} />
          <Stat label={t('atwi.as.stat.windows')} value={soNguyenVn(m.mau_so_lich)}
            hint={tf('atwi.as.stat.windowsHint', {
              perDay: soNguyenVn(m.cua_so_trong_ngay), actual: soNguyenVn(m.so_cua_so_thuc_te),
            })} />
          <Stat label={t('atwi.as.stat.critical')} value={soNguyenVn(soNguyCap)}
            hint={tf('atwi.as.stat.criticalHint', { total: soNguyenVn(m.so_don_vi_la) })} />
          <Stat label={t('atwi.as.stat.gap')} value={soNguyenVn(soThieuHut)}
            hint={t('atwi.as.stat.gapHint')} />
          <Stat label={t('atwi.as.stat.notMeasured')} value={soNguyenVn(soKhongDo)}
            hint={t('atwi.as.stat.notMeasuredHint')} />
        </StatRow>

        <div className="u-flex-col u-gap-3 u-mt-4">
          <p className="u-muted u-sm">
            {tf('atwi.as.thresholds', {
              n: soVn(m.nguong?.normalMax ?? 60, 0),
              w: soVn(m.nguong?.watchMax ?? 75, 0),
              h: soVn(m.nguong?.highMax ?? 85, 0),
            })}
          </p>
          {soDonLe > 0 && (
            <Alert tone="info">
              {tf('atwi.as.singlePeakSummary', {
                n: soNguyenVn(soDonLe),
                total: soNguyenVn(m.so_don_vi),
                threshold: soVn(m.nguong_dinh_don_le ?? 10, 0),
              })}
            </Alert>
          )}
          {m.canh_bao_gop.length > 0 && (
            <div className="u-flex-col u-gap-1">
              <Button size="sm" variant="ghost"
                icon={moCanhBao ? 'fa-chevron-down' : 'fa-chevron-right'}
                onClick={() => setMoCanhBao(v => !v)}
              >
                {tf('atwi.as.mergeWarnings', { n: m.canh_bao_gop.length })}
              </Button>
              {moCanhBao && m.canh_bao_gop.map((w, i) => (
                <Alert key={i} tone="warning">{w}</Alert>
              ))}
            </div>
          )}
          {/* `m.disclaimer` của bộ tính KHÔNG hiển thị ở đây: nó là tiếng Việt
              không dấu nằm trong dữ liệu, nên ở bản tiếng Anh sẽ ra một đoạn
              không ai đọc được — mà nội dung thì đã có ở cảnh báo đầu trang
              bằng đúng ngôn ngữ đang chọn. */}
          {m.nguon_bao_cao && (
            <p className="u-muted u-sm">
              {tf('atwi.as.source', { file: m.nguon_bao_cao, at: m.sinh_luc || '—' })}
            </p>
          )}
        </div>
      </Panel>

      <Toolbar>
        <Toolbar.Group label={t('atwi.as.scope')}>
          <Button size="sm" active={phamVi === 'acc'} onClick={() => setPhamVi('acc')}>
            {tf('atwi.as.scopeAcc', { n: dsAcc.length })}
          </Button>
          <Button size="sm" active={phamVi === 'san_bay'} onClick={() => setPhamVi('san_bay')}>
            {tf('atwi.as.scopeAirports', { n: data.don_vi.filter(u => u.loai === 'san_bay').length })}
          </Button>
          <Button size="sm" active={phamVi === 'nhanh'} onClick={() => setPhamVi('nhanh')}>
            {tf('atwi.as.scopeBranches', { n: dsNhanh.length })}
          </Button>
        </Toolbar.Group>
      </Toolbar>

      <AtwiThreeGroups data={data} />

      <AtwiRankingTable
        data={data}
        groups={nhomHienTai}
        branchesOf={phamVi === 'san_bay' ? (ma => nhanhCua(data, ma)) : undefined}
        title={t('atwi.as.rank.title')}
        subtitle={t('atwi.as.rank.subtitle')}
      />

      {/* Ba biểu đồ dưới chỉ nhận ĐƠN VỊ LÁ, nên ở phạm vi Sân bay chúng bỏ 6
          dòng gộp của sân có tách nhánh (giữ lại là cộng trùng với chính hai
          nhánh của nó). Phải nói ra: 21 cơ sở ở bảng xếp hạng mà 15 dòng ở
          nhiệt đồ, người đọc không được tự đoán 6 sân kia đi đâu. */}
      {thieuODoThi > 0 && (
        <Alert tone="info">
          {tf('atwi.as.chartScopeNote', {
            shown: soNguyenVn(dsBieuDo?.length ?? 0),
            hidden: soNguyenVn(thieuODoThi),
            list: dsCoNhanh.map(u => u.ten).join(', '),
          })}
        </Alert>
      )}

      <AtwiHeatmap data={data} rows={dsBieuDo} />
      <AtwiDistribution data={data} rows={dsBieuDo} />
      <AtwiDailyTrend data={data} rows={dsBieuDo} />
    </div>
  );
};

export default AtwiAssessmentPanel;
