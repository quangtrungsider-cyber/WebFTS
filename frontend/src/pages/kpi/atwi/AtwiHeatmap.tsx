/* Nhiệt đồ cơ sở × 24 giờ. Nhãn cột ghi CẢ giờ Việt Nam lẫn giờ UTC.
 *
 * Hai đại lượng, trả lời hai câu hỏi khác hẳn nhau — người dùng chọn bằng nút:
 *   `dinh`  — ATWI đỉnh trong giờ đó. Trả lời "giờ nào TỪNG căng nhất".
 *   `tanSuat` — % số cửa sổ 5 phút của chính giờ đó vượt ngưỡng, đếm trên cả
 *               kỳ. Trả lời "giờ nào THƯỜNG XUYÊN vượt ngưỡng".
 *
 * Bố trí ca trực phải đọc cột `tanSuat`: một giờ có đỉnh 128 % đúng một lần
 * trong tháng không đòi hỏi thêm người bằng một giờ vượt ngưỡng 25/30 ngày.
 * Vì vậy mặc định mở ở `tanSuat`. */
import React, { useMemo, useState } from 'react';
import { Panel, Button, Toolbar } from '../../../components/ui';
import { useI18n } from '../../../i18n';
import type { AtwiAssessment, AtwiAssessmentUnit } from '../../../types/atwi';
import {
  bandToLevel, gioUtcCua, hai, mucCua, nguongCua, soVn, xepTheoMean,
} from './atwiAssessment';

type DaiLuong = 'tanSuat' | 'dinh';

interface Props {
  data: AtwiAssessment;
  /** Lọc sẵn danh sách cơ sở (ví dụ chỉ nhóm ACC). Mặc định: tất cả đơn vị lá. */
  rows?: AtwiAssessmentUnit[];
}

/** Mức màu của ô theo tần suất vượt ngưỡng. Không dùng ngưỡng ATWI ở đây vì
 *  đơn vị khác hẳn (% thời gian, không phải % tải). */
const mucTanSuat = (v: number | null): string => {
  if (v === null || v === undefined) return 'none';
  if (v <= 0) return 'zero';
  if (v < 5) return 'low';
  if (v < 20) return 'mid';
  if (v < 50) return 'high';
  return 'over';
};

export const AtwiHeatmap: React.FC<Props> = ({ data, rows }) => {
  const { t } = useI18n();
  const [daiLuong, setDaiLuong] = useState<DaiLuong>('tanSuat');
  const ng = nguongCua(data.meta);
  const lech = data.meta.lech_gio_vn ?? 7;

  const dsCoSo = useMemo(() => {
    // Mặc định bỏ dòng gộp của sân bay có tách nhánh: nhiệt đồ xếp ca cần nhìn
    // vào VỊ TRÍ TRỰC thật, dòng gộp làm điểm nghẽn bị trung bình hoá.
    const base = rows ?? data.don_vi.filter(u => !u.co_nhanh);
    return xepTheoMean(base);
  }, [data, rows]);

  const gio = useMemo(() => Array.from({ length: 24 }, (_, h) => h), []);

  const oCua = (u: AtwiAssessmentUnit, h: number) => {
    const v = daiLuong === 'dinh' ? u.dinh_tung_gio?.[h] ?? null : u.ty_le_vuot_tung_gio?.[h] ?? null;
    const lop = daiLuong === 'dinh'
      ? `atwi-hm__cell--${bandToLevel(mucCua(v, ng))}`
      : `atwi-hm__cell--f-${mucTanSuat(v)}`;
    const nhan = v === null
      ? t('atwi.as.hm.noData')
      : `${soVn(v, daiLuong === 'dinh' ? 1 : 1)}%`;
    const title = `${u.ten} · ${hai(h)}:00 VN (${hai(gioUtcCua(h, lech))}:00 UTC) — ${nhan}`;
    return (
      <td key={h} className={`atwi-hm__cell ${lop}`} title={title}>
        <span className="atwi-hm__num">{v === null ? '' : soVn(v, v >= 100 ? 0 : 1)}</span>
      </td>
    );
  };

  return (
    <Panel
      title={t('atwi.as.hm.title')}
      subtitle={t('atwi.as.hm.subtitle')}
      icon="fa-table-cells"
      actions={(
        <Toolbar.Group label={t('atwi.as.hm.metric')}>
          <Button size="sm" active={daiLuong === 'tanSuat'} onClick={() => setDaiLuong('tanSuat')}>
            {t('atwi.as.hm.metricFreq')}
          </Button>
          <Button size="sm" active={daiLuong === 'dinh'} onClick={() => setDaiLuong('dinh')}>
            {t('atwi.as.hm.metricPeak')}
          </Button>
        </Toolbar.Group>
      )}
      flush
    >
      <div className="atwi-hm">
        <div className="atwi-hm__scroll">
          <table className="atwi-hm__table">
            <thead>
              <tr>
                <th className="atwi-hm__corner" rowSpan={2}>{t('atwi.as.col.unit')}</th>
                <th className="atwi-hm__hrow" colSpan={24}>{t('atwi.as.hm.hourVn')}</th>
              </tr>
              <tr>
                {gio.map(h => (
                  <th key={h} className="atwi-hm__hour" scope="col">
                    <span className="atwi-hm__hvn">{hai(h)}</span>
                    <span className="atwi-hm__hutc">{hai(gioUtcCua(h, lech))}</span>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {dsCoSo.map(u => (
                <tr key={u.ma}>
                  <th scope="row" className="atwi-hm__unit" title={u.ten}>
                    <span className="atwi-hm__uname">{u.ten}</span>
                    <span className="atwi-hm__uksv">{t('atwi.as.ksvklShort')} {u.ksvkl ?? '—'}</span>
                  </th>
                  {gio.map(h => oCua(u, h))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="atwi-hm__foot">
          <div className="atwi-hm__legend">
            <span className="u-muted u-sm">{t('atwi.as.hm.legend')}</span>
            {daiLuong === 'dinh' ? (
              <>
                <span className="atwi-hm__key atwi-hm__cell--low">&lt; {soVn(ng.normalMax, 0)}%</span>
                <span className="atwi-hm__key atwi-hm__cell--mid">&lt; {soVn(ng.watchMax, 0)}%</span>
                <span className="atwi-hm__key atwi-hm__cell--high">&lt; {soVn(ng.highMax, 0)}%</span>
                <span className="atwi-hm__key atwi-hm__cell--over">≥ {soVn(ng.highMax, 0)}%</span>
              </>
            ) : (
              <>
                <span className="atwi-hm__key atwi-hm__cell--f-zero">0%</span>
                <span className="atwi-hm__key atwi-hm__cell--f-low">&lt; 5%</span>
                <span className="atwi-hm__key atwi-hm__cell--f-mid">&lt; 20%</span>
                <span className="atwi-hm__key atwi-hm__cell--f-high">&lt; 50%</span>
                <span className="atwi-hm__key atwi-hm__cell--f-over">≥ 50%</span>
              </>
            )}
            <span className="atwi-hm__key atwi-hm__cell--none">{t('atwi.as.hm.noData')}</span>
          </div>
          <p className="u-muted u-sm atwi-hm__note">
            {daiLuong === 'dinh' ? t('atwi.as.hm.notePeak') : t('atwi.as.hm.noteFreq')}
          </p>
        </div>
      </div>
    </Panel>
  );
};

export default AtwiHeatmap;
