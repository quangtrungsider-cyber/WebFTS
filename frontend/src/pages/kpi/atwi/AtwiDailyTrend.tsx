/* Diễn biến ATWI theo từng ngày — biểu đồ đường SVG.
 *
 * Vì sao cần: một ngày cao điểm cho biết *đỉnh*, không cho biết *tần suất lặp
 * lại của đỉnh* — mà biên chế phải căn theo tần suất. Dải min–max theo ngày là
 * lý do không được suy từ một ngày ra cả kỳ.
 *
 * Hai đại lượng: `mean` (tải thường xuyên của ngày đó — đại lượng xếp hạng) và
 * `dinh` (đỉnh của ngày đó). Mặc định mở ở `mean` cho khớp cách xếp hạng. */
import React, { useEffect, useMemo, useState } from 'react';
import { Button, Panel, Toolbar } from '../../../components/ui';
import { useI18n } from '../../../i18n';
import type { AtwiAssessment, AtwiAssessmentUnit } from '../../../types/atwi';
import { nguongCua, ngayNgan, soVn, xepTheoMean } from './atwiAssessment';

type DaiLuong = 'mean' | 'dinh';

interface Props {
  data: AtwiAssessment;
  rows?: AtwiAssessmentUnit[];
  /** Số cơ sở vẽ sẵn khi mở (xếp theo ATWI trung bình). */
  macDinh?: number;
}

const W = 960;
const H = 320;
const PAD = { top: 16, right: 16, bottom: 34, left: 44 };

/** Màu đường kẻ: token `--atwi-series-*` đặt trong `styles/pages/atwi.css`, có
 *  bản riêng cho nền sáng và nền tối. Không đặt mã màu cứng ở đây. */
const MAU = Array.from({ length: 8 }, (_, i) => `var(--atwi-series-${i + 1})`);

export const AtwiDailyTrend: React.FC<Props> = ({ data, rows, macDinh = 6 }) => {
  const { t } = useI18n();
  const [daiLuong, setDaiLuong] = useState<DaiLuong>('mean');
  const ng = nguongCua(data.meta);
  const ngay = data.meta.ds_ngay || [];

  const dsCoSo = useMemo(
    () => xepTheoMean(rows ?? data.don_vi.filter(u => !u.co_nhanh)),
    [data, rows],
  );
  const [chon, setChon] = useState<string[]>(() => dsCoSo.slice(0, macDinh).map(u => u.ma));

  // Đổi phạm vi (ACC → Sân bay → Vị trí trực) thì danh sách cơ sở đổi hẳn, nên
  // phải chọn lại. Thiếu đoạn này thì `chon` còn giữ mã của phạm vi CŨ, không
  // mã nào khớp danh sách mới và biểu đồ ra TRỐNG TRƠN — đã gặp đúng lỗi đó
  // khi bấm từ "ACC và phân khu" sang "Sân bay".
  const khoaDanhSach = dsCoSo.map(u => u.ma).join('|');
  useEffect(() => {
    setChon(dsCoSo.slice(0, macDinh).map(u => u.ma));
    // `dsCoSo`/`macDinh` được gói trong `khoaDanhSach`; thêm vào đây sẽ chạy lại
    // mỗi lần dựng và xoá lựa chọn của người dùng.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [khoaDanhSach]);

  const daVe = dsCoSo.filter(u => chon.includes(u.ma));
  const chuoiCua = (u: AtwiAssessmentUnit) =>
    (daiLuong === 'mean' ? u.mean_theo_ngay : u.dinh_theo_ngay) || [];

  // Trần trục Y: lấy giá trị lớn nhất của các đường ĐANG vẽ, làm tròn lên bội
  // số 20, tối thiểu phủ hết ngưỡng Nguy cấp để đường ngưỡng luôn nhìn thấy.
  const tranY = useMemo(() => {
    const vs = daVe.flatMap(u => chuoiCua(u).filter((v): v is number => v !== null));
    const m = vs.length ? Math.max(...vs) : 0;
    return Math.max(Math.ceil(Math.max(m, ng.highMax) / 20) * 20, 20);
  }, [daVe, daiLuong, ng.highMax]);

  const n = Math.max(ngay.length, 1);
  const x = (i: number) => PAD.left + (n === 1 ? 0 : (i * (W - PAD.left - PAD.right)) / (n - 1));
  const y = (v: number) => H - PAD.bottom - (v / tranY) * (H - PAD.top - PAD.bottom);

  const duong = (u: AtwiAssessmentUnit) => {
    const vs = chuoiCua(u);
    let d = '';
    let dangVe = false;
    vs.forEach((v, i) => {
      if (v === null) { dangVe = false; return; }   // ngày không đo được: NGẮT đường, không nối qua
      d += `${dangVe ? 'L' : 'M'}${x(i).toFixed(1)} ${y(v).toFixed(1)} `;
      dangVe = true;
    });
    return d.trim();
  };

  const dsMoc = [ng.normalMax, ng.watchMax, ng.highMax].filter(v => v <= tranY);
  const buocNhan = Math.max(1, Math.ceil(n / 15));

  return (
    <Panel
      title={t('atwi.as.trend.title')}
      subtitle={t('atwi.as.trend.subtitle')}
      icon="fa-chart-line"
      actions={(
        <Toolbar.Group label={t('atwi.as.hm.metric')}>
          <Button size="sm" active={daiLuong === 'mean'} onClick={() => setDaiLuong('mean')}>
            {t('atwi.as.trend.metricMean')}
          </Button>
          <Button size="sm" active={daiLuong === 'dinh'} onClick={() => setDaiLuong('dinh')}>
            {t('atwi.as.trend.metricPeak')}
          </Button>
        </Toolbar.Group>
      )}
    >
      <div className="atwi-trend">
        <svg className="atwi-trend__svg" viewBox={`0 0 ${W} ${H}`} role="img"
          aria-label={t('atwi.as.trend.title')}>
          {/* lưới + nhãn trục Y */}
          {Array.from({ length: 5 }, (_, i) => (tranY / 4) * i).map(v => (
            <g key={`gy-${v}`}>
              <line className="atwi-chart__grid" x1={PAD.left} x2={W - PAD.right} y1={y(v)} y2={y(v)} />
              <text className="atwi-chart__tick" x={PAD.left - 6} y={y(v) + 4} textAnchor="end">{soVn(v, 0)}</text>
            </g>
          ))}
          {/* đường ngưỡng 60 / 75 / 85 */}
          {dsMoc.map((v, i) => (
            <g key={`ng-${v}`}>
              <line className={`atwi-trend__thr atwi-trend__thr--${['mid', 'high', 'over'][i] || 'over'}`}
                x1={PAD.left} x2={W - PAD.right} y1={y(v)} y2={y(v)} />
              <text className="atwi-trend__thrlbl" x={W - PAD.right - 2} y={y(v) - 4} textAnchor="end">
                {soVn(v, 0)}%
              </text>
            </g>
          ))}
          {/* trục X */}
          <line className="atwi-chart__axis" x1={PAD.left} x2={W - PAD.right} y1={H - PAD.bottom} y2={H - PAD.bottom} />
          {ngay.map((d, i) => (i % buocNhan === 0 ? (
            <text key={d} className="atwi-chart__tick" x={x(i)} y={H - PAD.bottom + 16} textAnchor="middle">
              {ngayNgan(d)}
            </text>
          ) : null))}
          {/* đường của từng cơ sở */}
          {daVe.map((u, i) => (
            <g key={u.ma} style={{ color: MAU[dsCoSo.findIndex(z => z.ma === u.ma) % MAU.length] }}>
              <path className="atwi-trend__line" d={duong(u)} />
              {chuoiCua(u).map((v, j) => (v === null ? null : (
                <circle key={`${u.ma}-${j}`} className="atwi-trend__dot" cx={x(j)} cy={y(v)} r={2.4}>
                  <title>{`${u.ten} · ${ngay[j]} — ${soVn(v, 2)}%`}</title>
                </circle>
              )))}
            </g>
          ))}
          <text className="atwi-chart__label" x={PAD.left} y={PAD.top - 4}>
            {daiLuong === 'mean' ? t('atwi.as.trend.axisMean') : t('atwi.as.trend.axisPeak')}
          </text>
        </svg>

        <div className="atwi-trend__picker">
          <div className="u-sm u-muted atwi-trend__pickerhead">{t('atwi.as.trend.pick')}</div>
          <div className="atwi-trend__list">
            {dsCoSo.map((u, i) => {
              const on = chon.includes(u.ma);
              return (
                <label key={u.ma} className={`atwi-trend__item ${on ? 'is-on' : ''}`}>
                  <input
                    type="checkbox"
                    checked={on}
                    onChange={() => setChon(s => (on ? s.filter(m => m !== u.ma) : [...s, u.ma]))}
                  />
                  <span className="atwi-trend__swatch" style={{ color: MAU[i % MAU.length] }} aria-hidden="true" />
                  <span className="atwi-trend__iname">{u.ten}</span>
                  <span className="u-muted u-sm">{soVn(u.mean, 1)}</span>
                </label>
              );
            })}
          </div>
        </div>
      </div>
    </Panel>
  );
};

export default AtwiDailyTrend;
