/* Phân bố mức tải cả kỳ — mỗi cơ sở ở mức nào bao nhiêu % thời gian.
 *
 * Đây là phần mà một con số đỉnh KHÔNG cho được. Một cơ sở đạt đỉnh 164,8 %
 * đúng một lần trong tháng và một cơ sở vượt ngưỡng ở cùng khung giờ gần như
 * mọi ngày là hai bài toán nhân lực khác hẳn nhau — cột *tỷ lệ thời gian* và
 * cột *số ngày chạm* tách được hai trường hợp đó.
 *
 * Mẫu số của mọi tỷ lệ là MẪU SỐ LỊCH (288 cửa sổ × số ngày), không phải số cửa
 * sổ thực có: lấy mẫu số thực thì một cơ sở vắng khách sẽ có "tỷ lệ thời gian
 * Bình thường" tính trên ít giờ hơn cơ sở khác, hai con số không còn so sánh
 * được với nhau. */
import React from 'react';
import { DataTable, Panel, type DataTableColumn } from '../../../components/ui';
import { useI18n } from '../../../i18n';
import type { AtwiAssessment, AtwiAssessmentUnit } from '../../../types/atwi';
import { ATWI_BANDS, bandToLevel, soNguyenVn, soVn, xepTheoMean } from './atwiAssessment';

interface Props {
  data: AtwiAssessment;
  rows?: AtwiAssessmentUnit[];
}

export const AtwiDistribution: React.FC<Props> = ({ data, rows }) => {
  const { t } = useI18n();
  const tf = (key: string, vars: Record<string, string | number>): string =>
    Object.entries(vars).reduce((s, [k, v]) => s.split(`{${k}}`).join(String(v)), t(key));

  const dsCoSo = xepTheoMean(rows ?? data.don_vi.filter(u => !u.co_nhanh));
  const soNgay = data.meta.so_ngay || 0;

  const thanhPhanBo = (u: AtwiAssessmentUnit) => {
    const tong = ATWI_BANDS.reduce((s, b) => s + (u.ty_le?.[b] ?? 0), 0);
    if (!tong) {
      return <span className="u-muted">{t('atwi.as.noValue')}</span>;
    }
    return (
      <div className="atwi-dist__bar" role="img" aria-label={ATWI_BANDS.map(b => `${t(`atwi.band.${b}`)} ${soVn(u.ty_le?.[b], 1)}%`).join(', ')}>
        {ATWI_BANDS.map(b => {
          const v = u.ty_le?.[b] ?? 0;
          if (v <= 0) return null;
          return (
            <span
              key={b}
              className={`atwi-dist__seg atwi-dist__seg--${bandToLevel(b)}`}
              style={{ width: `${(v / tong) * 100}%` }}
              title={`${t(`atwi.band.${b}`)}: ${soVn(v, 2)}%`}
            />
          );
        })}
      </div>
    );
  };

  const cotTyLe = (b: typeof ATWI_BANDS[number]): DataTableColumn<AtwiAssessmentUnit> => ({
    key: `ty-${b}`,
    header: t(`atwi.band.${b}`),
    align: 'right',
    render: u => {
      const v = u.ty_le?.[b] ?? null;
      if (v === null) return <span className="u-muted">{t('atwi.as.noValue')}</span>;
      // MỘT chữ số thập phân — đúng như bản báo cáo Word. Thêm chữ số ở đây sẽ
      // làm bảng web lệch bản in (0,05 so với 0,1) mà không ai truy được vì
      // sao; giá trị đầy đủ nằm ở tooltip nên không mất thông tin.
      // Mức Nguy cấp in đậm kể cả khi hiển thị 0,0: 0,9 % số cửa sổ của cả
      // tháng vẫn là gần 78 cửa sổ 5 phút ở trạng thái quá tải.
      const nhan = soVn(v, 1);
      const day = b === 'critical' && v > 0;
      const o = day
        ? <strong className="atwi-level--over">{nhan}</strong>
        : <span className={v > 0 ? undefined : 'u-muted'}>{nhan}</span>;
      return <span title={`${t(`atwi.band.${b}`)}: ${soVn(v, 2)}% · ${soNguyenVn(u.so_cua_so?.[b])} ${t('atwi.as.windowsShort')}`}>{o}</span>;
    },
  });

  const columns: DataTableColumn<AtwiAssessmentUnit>[] = [
    {
      key: 'stt', header: '#', align: 'right', width: 40,
      render: (_u, i) => <span className="u-muted">{i + 1}</span>,
    },
    {
      key: 'ten', header: t('atwi.as.col.unit'), wrap: true,
      render: u => (
        <div className="atwi-rank__unit">
          <span>{u.ten}</span>
          {u.nhanh && <span className="ui-badge atwi-rank__branch">{u.nhanh}</span>}
        </div>
      ),
    },
    { key: 'ksvkl', header: t('atwi.as.ksvklShort'), align: 'right', width: 60, render: u => soNguyenVn(u.ksvkl) },
    {
      key: 'mean', header: t('atwi.as.col.mean'), align: 'right',
      render: u => u.mean === null
        ? <span className="u-muted">{t('atwi.as.noValue')}</span>
        : <strong>{soVn(u.mean, 2)}</strong>,
    },
    {
      key: 'dai', header: t('atwi.as.col.dailyRange'), align: 'right',
      render: u => (u.mean_ngay_min === null || u.mean_ngay_max === null)
        ? <span className="u-muted">{t('atwi.as.noValue')}</span>
        : <span className="u-mono u-sm">{soVn(u.mean_ngay_min, 2)} – {soVn(u.mean_ngay_max, 2)}</span>,
    },
    { key: 'phanbo', header: t('atwi.as.col.distribution'), render: thanhPhanBo, width: 160 },
    ...ATWI_BANDS.map(cotTyLe),
    {
      key: 'ngayCritical', header: t('atwi.as.col.daysCritical'), align: 'right',
      render: u => {
        const v = u.ngay_critical ?? 0;
        const nhan = `${soNguyenVn(v)}/${soNguyenVn(u.so_ngay_do ?? soNgay)}`;
        return v > 0 ? <strong className="atwi-level--over">{nhan}</strong> : <span className="u-muted">{nhan}</span>;
      },
    },
    {
      key: 'ngayVuot', header: t('atwi.as.col.daysOver'), align: 'right',
      render: u => <span className="u-muted">{soNguyenVn(u.ngay_vuot ?? 0)}/{soNguyenVn(u.so_ngay_do ?? soNgay)}</span>,
    },
    {
      key: 'khungGio', header: t('atwi.as.col.recurringHours'), wrap: true,
      render: u => (u.gio_vuot_khung && u.gio_vuot_khung !== '—')
        ? <span className="u-mono u-sm">{u.gio_vuot_khung}</span>
        : <span className="u-muted">—</span>,
    },
  ];

  return (
    <Panel
      title={t('atwi.as.dist.title')}
      subtitle={tf('atwi.as.dist.subtitle', {
        windows: soNguyenVn(data.meta.cua_so_trong_ngay),
        days: soNguyenVn(soNgay),
        total: soNguyenVn(data.meta.mau_so_lich),
      })}
      icon="fa-chart-simple"
      flush
      footer={(
        <div className="atwi-as__notes">
          <p className="u-muted u-sm">{t('atwi.as.dist.noteDenominator')}</p>
          <p className="u-muted u-sm">{tf('atwi.as.dist.noteRecurring', {
            pc: soVn((data.meta.ty_le_gio_thuong_xuyen ?? 0.2) * 100, 0),
            normalMax: soVn(data.meta.nguong?.normalMax ?? 60, 0),
          })}</p>
        </div>
      )}
    >
      <DataTable
        className="atwi-dist"
        columns={columns}
        rows={dsCoSo}
        rowKey={u => u.ma}
        compact
        maxHeight={520}
        emptyText={t('atwi.as.empty')}
      />
    </Panel>
  );
};

export default AtwiDistribution;
