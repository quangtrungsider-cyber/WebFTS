/* Bảng xếp hạng ATWI — xếp theo ATWI TRUNG BÌNH, tách nhóm theo biên chế.
 *
 * BA QUY TẮC KHÔNG ĐƯỢC ĐỔI (mỗi quy tắc đã trả giá một lần):
 *
 * 1. Xếp theo `mean`, KHÔNG theo `max`. Sức chứa một cửa sổ 5 phút ở nhóm biên
 *    chế nhỏ nhất (02 KSVKL) chỉ là 600 giây công, nên MỘT tàu bay duy nhất đã
 *    đẩy đỉnh lên hàng chục phần trăm: Tuy Hoà 88 chuyến cả tháng mà đỉnh
 *    17,7 % (đỉnh/TB = 104×). Xếp theo đỉnh thì Liên Khương (1.126 chuyến)
 *    đứng trên Đà Nẵng (7.421 chuyến) — bản báo cáo trước đã làm vậy và bị bác.
 *    Cột đỉnh VẪN GIỮ vì là thông tin khai thác thật, chỉ không dùng để sắp thứ tự.
 *
 * 2. Tách nhóm theo biên chế. ATWI là tỷ lệ phần trăm trên sức chứa RIÊNG của
 *    từng cơ sở, nên mẫu số chênh đúng 3 lần giữa cơ sở 6 KSVKL và cơ sở 2
 *    KSVKL — xếp chung một bảng thì hai cột phần trăm không so sánh được.
 *    Cột *Tải tuyệt đối (giờ công)* là đại lượng DUY NHẤT so sánh được giữa các
 *    nhóm; `so_tau_bay` đặt ngay cạnh để người đọc tự đối chiếu.
 *
 * 3. Cơ sở không đo được VẪN hiện dòng, ô số để TRỐNG (không phải 0), kèm lý do.
 *    Biến mất im lặng là kiểu hỏng khó phát hiện nhất — ba đơn vị VVCI/VVRG/VVVD
 *    từng biến mất khỏi bảng mà không ai thấy. */
import React, { useState } from 'react';
import { DataTable, Panel, StatusBadge, type BadgeTone, type DataTableColumn } from '../../../components/ui';
import { useI18n } from '../../../i18n';
import type { AtwiAssessment, AtwiAssessmentUnit } from '../../../types/atwi';
import {
  bandToLevel, mocNgan, nguongCua, soNguyenVn, soVn, type AtwiUnitGroup,
} from './atwiAssessment';

const TONE: Record<string, BadgeTone> = {
  normal: 'success', watch: 'warning', high: 'danger', critical: 'danger',
};

interface Props {
  data: AtwiAssessment;
  groups: AtwiUnitGroup[];
  /** Nhánh TWR/APP của một sân bay — trả về [] nếu sân đó không tách. */
  branchesOf?: (ma: string) => AtwiAssessmentUnit[];
  title: React.ReactNode;
  subtitle?: React.ReactNode;
}

export const AtwiRankingTable: React.FC<Props> = ({ data, groups, branchesOf, title, subtitle }) => {
  const { t } = useI18n();
  const tf = (key: string, vars: Record<string, string | number>): string =>
    Object.entries(vars).reduce((s, [k, v]) => s.split(`{${k}}`).join(String(v)), t(key));
  const ng = nguongCua(data.meta);
  const nguongDonLe = data.meta.nguong_dinh_don_le ?? 10;

  /** Sân bay đang bung nhánh TWR/APP. */
  const [bung, setBung] = useState<string[]>([]);
  const doiBung = (ma: string) =>
    setBung(s => (s.includes(ma) ? s.filter(m => m !== ma) : [...s, ma]));

  const khongDoDuoc = (u: AtwiAssessmentUnit) => u.mean === null;

  /** Tiêu đề cột kèm chú giải hiện khi di chuột.
   *
   *  Bảng có BỐN cột phần trăm nhìn na ná nhau (TB, p95, đỉnh, đỉnh/TB) mà ý
   *  nghĩa khác hẳn, và hai trong số đó từng bị dùng nhầm chỗ — xem ba quy tắc
   *  ở đầu tệp. Người dùng hỏi thẳng 28/12/2026 là không hiểu cột `đỉnh/TB`,
   *  nên mỗi chú giải nói rõ CÔNG THỨC chứ không diễn giải chung chung.
   *
   *  Dùng `title` thuần HTML thay vì tooltip tự dựng: nó đọc được bằng trình
   *  đọc màn hình, không cần JavaScript, và không bị cắt bởi vùng cuộn ngang
   *  của bảng — bảng này rộng hơn màn hình nên tooltip tự dựng sẽ bị che.
   *  `tabIndex` để bàn phím cũng tới được, không chỉ chuột. */
  const th = (nhan: string, goiY: string) => (
    <span className="atwi-rank__th" title={goiY} tabIndex={0}>{nhan}</span>
  );

  const oTrong = <span className="u-muted" title={t('atwi.as.noValueHint')}>{t('atwi.as.noValue')}</span>;

  /** Thanh ATWI trung bình + vạch ngưỡng 60 / 75 / 85 ngay trên thanh.
   *  Trục của thanh là 0–100 %, nên vạch nằm đúng vị trí tuyệt đối. */
  const gauge = (u: AtwiAssessmentUnit) => {
    if (khongDoDuoc(u)) return oTrong;
    const v = u.mean ?? 0;
    const lv = bandToLevel(u.muc);
    return (
      <div className="atwi-rank__gauge">
        <span className={`atwi-rank__num atwi-level--${lv}`}><strong>{soVn(v, 2)}</strong></span>
        <span className={`atwi-rank__track atwi-level--${lv}`}
          title={tf('atwi.as.gaugeHint', { value: soVn(v, 2), n: soVn(ng.normalMax, 0), w: soVn(ng.watchMax, 0), h: soVn(ng.highMax, 0) })}>
          <span className="atwi-rank__fill" style={{ width: `${Math.min(100, v)}%` }} />
          <span className="atwi-rank__tick" style={{ left: `${ng.normalMax}%` }} />
          <span className="atwi-rank__tick" style={{ left: `${ng.watchMax}%` }} />
          <span className="atwi-rank__tick atwi-rank__tick--over" style={{ left: `${ng.highMax}%` }} />
        </span>
      </div>
    );
  };

  const columns: DataTableColumn<AtwiAssessmentUnit>[] = [
    {
      key: 'stt', header: '#', align: 'right', width: 40,
      render: (u, i) => (u.nhanh ? <i className="fa-solid fa-turn-up fa-rotate-90 u-muted" aria-hidden="true" /> : <span className="u-muted">{i + 1}</span>),
    },
    {
      key: 'ten', header: th(t('atwi.as.col.unit'), t('atwi.as.colHint.unit')), wrap: true,
      render: u => {
        const nhanh = branchesOf?.(u.ma) ?? [];
        return (
          <div className="atwi-rank__unit">
            {u.co_nhanh && nhanh.length > 0 && (
              <button
                type="button"
                className="ui-btn ui-btn--ghost ui-btn--sm ui-btn--icon atwi-rank__toggle"
                aria-expanded={bung.includes(u.ma)}
                title={tf(bung.includes(u.ma) ? 'atwi.as.collapseBranches' : 'atwi.as.expandBranches', { n: nhanh.length })}
                onClick={e => { e.stopPropagation(); doiBung(u.ma); }}
              >
                <i className={`fa-solid ${bung.includes(u.ma) ? 'fa-chevron-down' : 'fa-chevron-right'}`} aria-hidden="true" />
              </button>
            )}
            <span>{u.ten}</span>
            {u.nhanh && <span className="ui-badge atwi-rank__branch">{u.nhanh}</span>}
            {u.co_nhanh && nhanh.length > 0 && (
              <span className="ui-badge ui-badge--info atwi-rank__branch" title={t('atwi.as.aggregateHint')}>
                {t('atwi.as.aggregate')}
              </span>
            )}
            {u.can_xac_nhan && (
              <i className="fa-solid fa-triangle-exclamation u-muted" aria-hidden="true" title={t('atwi.as.needsConfirm')} />
            )}
          </div>
        );
      },
    },
    { key: 'ksvkl', header: th(t('atwi.as.ksvklShort'), t('atwi.as.colHint.ksvkl')), align: 'right', width: 56, render: u => soNguyenVn(u.ksvkl) },
    { key: 'mean', header: th(t('atwi.as.col.mean'), t('atwi.as.colHint.mean')), align: 'right', width: 170, render: gauge },
    { key: 'p95', header: th(t('atwi.as.col.p95'), t('atwi.as.colHint.p95')), align: 'right', render: u => (khongDoDuoc(u) ? oTrong : soVn(u.p95, 2)) },
    {
      key: 'max', header: th(t('atwi.as.col.max'), t('atwi.as.colHint.max')), align: 'right',
      render: u => (khongDoDuoc(u) ? oTrong : (
        <span>
          {soVn(u.max, 2)}
          {u.dinh_don_le && (
            <i className="fa-solid fa-circle-exclamation atwi-level--mid atwi-rank__warn" aria-hidden="true"
              title={tf('atwi.as.singlePeakHint', { ratio: soVn(u.ty_le_dinh_tb, 0), threshold: soVn(nguongDonLe, 0) })} />
          )}
        </span>
      )),
    },
    {
      key: 'ratio', header: th(t('atwi.as.col.peakRatio'), tf('atwi.as.colHint.peakRatio', { threshold: soVn(nguongDonLe, 0) })), align: 'right',
      render: u => (khongDoDuoc(u) || u.ty_le_dinh_tb === null ? oTrong : (
        <span className={u.dinh_don_le ? 'atwi-level--mid' : undefined}>{soVn(u.ty_le_dinh_tb, 0)}×</span>
      )),
    },
    {
      key: 'load', header: th(t('atwi.as.col.absLoad'), t('atwi.as.colHint.absLoad')), align: 'right',
      render: u => (u.tai_gio === null ? oTrong : <strong>{soVn(u.tai_gio, 1)}</strong>),
    },
    { key: 'flights', header: th(t('atwi.as.col.flights'), t('atwi.as.colHint.flights')), align: 'right', render: u => soNguyenVn(u.so_tau_bay) },
    {
      key: 'need', header: th(t('atwi.as.col.needed'), t('atwi.as.colHint.needed')), align: 'right',
      render: u => (u.ksvkl_can_thiet === null ? oTrong : soVn(u.ksvkl_can_thiet, 2)),
    },
    {
      key: 'gap', header: th(t('atwi.as.col.gap'), t('atwi.as.colHint.gap')), align: 'right',
      render: u => {
        const v = u.thieu_hut_vi_tri;
        if (v === null) return oTrong;
        return v > 0 ? <strong className="atwi-level--over">{soVn(v, 2)}</strong> : <span className="u-muted">—</span>;
      },
    },
    {
      key: 'peakAt', header: th(t('atwi.as.col.peakAtVn'), t('atwi.as.colHint.peakAtVn')), align: 'right',
      render: u => <span className="u-mono u-sm">{mocNgan(u.gio_dinh_vn)}</span>,
    },
    {
      key: 'band', header: th(t('atwi.as.col.band'), t('atwi.as.colHint.band')),
      render: u => (khongDoDuoc(u)
        ? <StatusBadge tone="neutral" label={t('atwi.as.notMeasurable')} />
        : <StatusBadge tone={TONE[u.muc || ''] || 'neutral'} label={t(`atwi.band.${u.muc}`)} />),
    },
    {
      key: 'reason', header: th(t('atwi.as.col.reason'), t('atwi.as.colHint.reason')), wrap: true,
      render: u => (u.ly_do_khong_do_duoc
        ? <span className="u-sm">{u.ly_do_khong_do_duoc}</span>
        : <span className="u-muted">—</span>),
    },
  ];

  /** Chèn các nhánh TWR/APP ngay dưới sân bay đang bung. */
  const rowsCua = (g: AtwiUnitGroup): AtwiAssessmentUnit[] => {
    if (!branchesOf) return g.rows;
    const ra: AtwiAssessmentUnit[] = [];
    for (const u of g.rows) {
      ra.push(u);
      if (bung.includes(u.ma)) ra.push(...branchesOf(u.ma));
    }
    return ra;
  };

  return (
    <Panel title={title} subtitle={subtitle} icon="fa-ranking-star" flush>
      <div className="atwi-as__groups">
        {groups.map(g => (
          <div key={g.id}>
            <div className="ui-panel__header">
              <div className="u-grow">
                <h3 className="ui-panel__title">{g.nhan}</h3>
                {g.ghiChu && <div className="ui-panel__subtitle">{g.ghiChu}</div>}
              </div>
            </div>
            <DataTable
              className="atwi-rank"
              columns={columns}
              rows={rowsCua(g)}
              rowKey={u => u.ma}
              compact
              emptyText={t('atwi.as.empty')}
            />
          </div>
        ))}
      </div>
    </Panel>
  );
};

export default AtwiRankingTable;
