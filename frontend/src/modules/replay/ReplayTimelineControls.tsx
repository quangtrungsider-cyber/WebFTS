import React from 'react';
import { useI18n } from '../../i18n';
import { Button } from '../../components/ui';

interface ReplayTimelineControlsProps {
  currentT: number;
  startT: number;
  endT: number;
  isPlaying: boolean;
  playbackRate: number;
  onPlayPause: () => void;
  onSeek: (t: number) => void;
  onStepForward: () => void;
  onStepBackward: () => void;
  onRateChange: (rate: number) => void;
  onReset: () => void;
}

const PLAYBACK_RATES = [0.25, 0.5, 1, 2, 5, 10, 20];

export const ReplayTimelineControls: React.FC<ReplayTimelineControlsProps> = ({
  currentT,
  startT,
  endT,
  isPlaying,
  playbackRate,
  onPlayPause,
  onSeek,
  onStepForward,
  onStepBackward,
  onRateChange,
  onReset
}) => {
  const { t } = useI18n();

  // Format simulation time t in seconds to HH:MM:SS
  const formatTime = (secs: number) => {
    const h = Math.floor(secs / 3600);
    const m = Math.floor((secs % 3600) / 60);
    const s = Math.floor(secs % 60);
    return `${h.toString().padStart(2, '0')}:${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
  };

  return (
    <div className="replay-timeline">
      <div className="replay-timeline__row">
        <div className="replay-timeline__buttons">
          <Button size="sm" iconOnly icon="fa-backward-fast" title={t('replay.resetToStart')} aria-label={t('replay.resetToStart')} onClick={onReset} />
          <Button size="sm" iconOnly icon="fa-backward" title={t('replay.back5')} aria-label={t('replay.back5')} onClick={onStepBackward} />
          <Button
            size="sm"
            variant="primary"
            iconOnly
            icon={isPlaying ? 'fa-pause' : 'fa-play'}
            title={isPlaying ? t('replay.pause') : t('replay.play')}
            aria-label={isPlaying ? t('replay.pause') : t('replay.play')}
            onClick={onPlayPause}
          />
          <Button size="sm" iconOnly icon="fa-forward" title={t('replay.forward5')} aria-label={t('replay.forward5')} onClick={onStepForward} />
        </div>

        <span className="replay-timeline__clock">{formatTime(currentT)}</span>
        <span className="replay-timeline__range">
          {t('replay.range')}: {formatTime(startT)} – {formatTime(endT)}
        </span>

        <div className="ui-toolbar__spacer" />

        <div className="replay-timeline__rates">
          <span className="replay-timeline__label">{t('replay.speed')}</span>
          {PLAYBACK_RATES.map(rate => (
            <Button
              key={rate}
              size="sm"
              variant="ghost"
              active={playbackRate === rate}
              onClick={() => onRateChange(rate)}
            >
              {rate}x
            </Button>
          ))}
        </div>
      </div>

      <div className="replay-timeline__slider">
        <span className="replay-timeline__mark">{formatTime(startT)}</span>
        <input
          type="range"
          className="replay-timeline__input"
          aria-label={t('replay.seek')}
          min={startT}
          max={endT}
          value={currentT}
          onChange={e => onSeek(Number(e.target.value))}
        />
        <span className="replay-timeline__mark">{formatTime(endT)}</span>
      </div>
    </div>
  );
};
