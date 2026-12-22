import maplibregl, { Map, NavigationControl, ScaleControl, MapOptions } from 'maplibre-gl';
import { Protocol } from 'pmtiles';
import { storage } from '../../utils/StorageManager';
import { settingsModal } from '../SettingsModal';
import { logger } from '../../utils/Logger';
import { TerrainToggleControl } from './TerrainToggleControl';
import { installVietnamKmlAirspaceControls } from './VietnamKmlAirspaceControls';

// Register the `pmtiles://` protocol once for the lifetime of the page so
// offline styles can read directly from a static .pmtiles archive. Guarded so
// reloading the MapDisplay module (HMR / test harnesses) does not re-register.
const PMTILES_PROTOCOL_KEY = '__webatmPmtilesRegistered__';
if (!(window as any)[PMTILES_PROTOCOL_KEY]) {
    maplibregl.addProtocol('pmtiles', new Protocol().tile);
    (window as any)[PMTILES_PROTOCOL_KEY] = true;
}

/**
 * MapDisplay - Core map functionality
 *
 * Handles MapLibre GL map initialization, base map management, and map style selection.
 * This is the foundation for the radar display, providing the canvas for aircraft
 * and other visualizations.
 */
export class MapDisplay {
    private map: Map | null = null;
    private mapContainer: string;
    private currentProjection: 'mercator' | 'globe' = 'mercator';
    private styleChangeCallback: (() => void) | null = null;
    private mapLoadCallback: (() => void) | null = null;

    // Map style constants
    private readonly DEFAULT_STYLE = 'https://api.maptiler.com/maps/satellite/style.json?key=r7j9fOc6Pmz3zl0yllGI';
    private readonly OFFLINE_STYLE = '/static/map/offline-style.json';
    private readonly STORAGE_KEY_STYLE = 'webatm-map-style';
    // Mốc thời gian lần gần nhất style từ xa không tải được. Dùng để KHÔNG thử
    // lại ngay ở lần tải trang kế tiếp — xem ghi chú ở initialize().
    private readonly STORAGE_KEY_REMOTE_FAIL = 'webatm-map-remote-fail-at';
    private readonly REMOTE_RETRY_COOLDOWN_MS = 10 * 60 * 1000;
    private readonly STORAGE_KEY_PROJECTION = 'webatm-map-projection';
    private readonly STORAGE_KEY_CENTER = 'map-center';
    private readonly STORAGE_KEY_ZOOM = 'map-zoom';

    // Tracks whether we've already swapped to the offline style after a
    // network failure, so we don't trigger the fallback repeatedly.
    private hasFallenBackToOffline = false;
    // Lần đổi style do NGƯỜI DÙNG bấm (khác với lần thử tự động lúc tải
    // trang). Chỉ lần do người dùng chủ động mới đáng báo lỗi ồn ào.
    private doiStyleDoNguoiDung = false;
    private currentStyle: string = '';

    // Always-present terrain toggle. Self-disables when the active style has
    // no raster-dem source. Created once in addControls() and refreshed on
    // every style.load.
    private terrainControl: TerrainToggleControl | null = null;

    // Default center and zoom for Vietnam FIR
    private readonly DEFAULT_CENTER: [number, number] = [108.0, 16.5];
    private readonly DEFAULT_ZOOM = 5;

    /**
     * Constructor
     * @param containerId - The ID of the HTML element to contain the map
     */
    constructor(containerId: string = 'map') {
        this.mapContainer = containerId;

        // Load saved projection from storage
        const savedProjection = storage.get<'mercator' | 'globe'>(this.STORAGE_KEY_PROJECTION);
        if (savedProjection === 'mercator' || savedProjection === 'globe') {
            this.currentProjection = savedProjection;
        }
    }

    /**
     * Initialize the map
     * Creates and configures the MapLibre GL map instance
     */
    public initialize(): void {
        if (this.map) {
            logger.warn('MapDisplay', 'Map already initialized');
            return;
        }

        // 21/12 (yêu cầu người dùng): LUÔN khởi động bằng MapTiler Satellite
        // + key mặc định — bỏ qua style đã lưu (style offline do fallback
        // phiên trước hoặc URL thiếu key từng làm mỗi lần F5 báo lỗi rồi
        // rơi về offline). Đổi style giữa phiên vẫn hoạt động bình thường.
        // 22/12: riêng cách làm trên KHÔNG đủ. Nếu mạng của máy trạm không ra
        // được api.maptiler.com thì LẦN TẢI TRANG NÀO cũng nổ toast lỗi rồi
        // mới rơi về offline — người dùng báo "cứ load lại trang là báo lỗi
        // bản đồ". Nên nhớ mốc hỏng gần nhất: trong 10 phút sau đó thì vào
        // thẳng offline, không gọi mạng, không toast. Hết 10 phút mới thử
        // lại, nên khi mạng hồi phục thì Satellite tự quay về mà không cần
        // xoá localStorage. Bấm "Apply Map Style" vẫn thử lại ngay lập tức.
        const mocHong = storage.get<number>(this.STORAGE_KEY_REMOTE_FAIL);
        const conHieuLuc = typeof mocHong === 'number'
            && Date.now() - mocHong < this.REMOTE_RETRY_COOLDOWN_MS;

        const initialStyle = conHieuLuc ? this.OFFLINE_STYLE : this.DEFAULT_STYLE;
        if (conHieuLuc) {
            const con = Math.ceil(
                (this.REMOTE_RETRY_COOLDOWN_MS - (Date.now() - (mocHong as number))) / 60000);
            logger.info('MapDisplay',
                `Style từ xa vừa hỏng, dùng bản đồ offline; sẽ thử lại sau ~${con} phút.`);
        }
        this.currentStyle = initialStyle;

        // Get saved view settings (center and zoom) from storage
        const savedCenter = storage.get<[number, number]>(this.STORAGE_KEY_CENTER);
        const savedZoom = storage.get<number>(this.STORAGE_KEY_ZOOM);

        const initialCenter = savedCenter || this.DEFAULT_CENTER;
        const initialZoom = savedZoom ?? this.DEFAULT_ZOOM;

        // Create map options
        const mapOptions: MapOptions = {
            container: this.mapContainer,
            style: initialStyle,
            center: initialCenter,
            zoom: initialZoom,
            pitch: 0,
            bearing: 0,
            // Disable MapLibre's symbol fade animation. The aircraft-labels
            // layer uses collision-based hiding (text-allow-overlap: false),
            // which fades labels in/out over 300 ms when their visibility
            // changes. BlueSky pushes aircraft data faster than 300 ms, so
            // each update re-runs placement and interrupts the in-flight
            // fades, producing visible label flicker. Setting fadeDuration
            // to 0 makes label show/hide instantaneous and removes the
            // flicker. The basemap (dark-matter-nolabels) has no symbol
            // labels, so this only affects WebATM's own entity layers.
            fadeDuration: 0
        };

        // Initialize the map
        this.map = new maplibregl.Map(mapOptions);

        // Add map controls
        this.addControls();

        // Set up event handlers
        this.setupEventHandlers();

        // Install VATM Vietnam Airspace/ATS Overlay Controls (KMZ)
        installVietnamKmlAirspaceControls(this.map);

        // Hide the map style message since we have a default style
        this.hideMapStyleMessage();

        logger.info('MapDisplay', 'MapDisplay initialized with style:', initialStyle);
    }

    /**
     * Add map controls (navigation, scale)
     */
    private addControls(): void {
        if (!this.map) return;

        // Add navigation control (zoom buttons, compass)
        this.map.addControl(new maplibregl.NavigationControl(), 'top-left');

        // Add scale control
        this.map.addControl(new maplibregl.ScaleControl(), 'bottom-left');

        // Add terrain toggle. Stays disabled until a style with a raster-dem
        // source is loaded.
        this.terrainControl = new TerrainToggleControl(1);
        this.map.addControl(this.terrainControl, 'top-left');

        logger.debug('MapDisplay', 'Map controls added');
    }

    /**
     * Set up map event handlers
     */
    private setupEventHandlers(): void {
        if (!this.map) return;

        // Handle map load event
        this.map.on('load', () => {
            logger.debug('MapDisplay', 'Map loaded');
            this.onMapLoad();
        });

        // Handle style load event (fired when style is loaded or changed)
        this.map.on('style.load', () => {
            logger.debug('MapDisplay', 'Map style loaded');
            this.onStyleLoad();
        });

        // Handle map errors
        this.map.on('error', (e) => {
            logger.error('MapDisplay', 'Map error:', e);
            this.onMapError(e);
        });

        // Handle move events for position display updates
        this.map.on('move', () => {
            this.onMapMove();
        });

        // Handle moveend events for bbox updates
        this.map.on('moveend', () => {
            this.onMapMoveEnd();
        });

        // Handle zoom events
        this.map.on('zoom', () => {
            this.onMapZoom();
        });
    }

    /**
     * Handle map load event
     */
    private onMapLoad(): void {
        logger.debug('MapDisplay', 'Map fully loaded and ready');

        // Invoke the map load callback if set
        if (this.mapLoadCallback) {
            this.mapLoadCallback();
        }
    }

    /**
     * Handle style load event
     */
    private onStyleLoad(): void {
        if (!this.map) return;

        // Style từ xa tải được => mạng đã thông, xoá mốc hỏng để lần tải
        // trang sau quay lại Satellite ngay thay vì chờ hết 10 phút.
        if (/^https?:/i.test(this.currentStyle)) {
            storage.remove(this.STORAGE_KEY_REMOTE_FAIL);
            this.doiStyleDoNguoiDung = false;
        }

        // Set projection when style loads
        this.map.setProjection({
            type: this.currentProjection
        });

        logger.debug('MapDisplay', 'Map style loaded, projection set to:', this.currentProjection);

        // Refresh terrain control: enable if the new style declares a
        // raster-dem source, disable otherwise.
        this.terrainControl?.refresh();

        // Notify listeners that style has changed (for re-adding layers)
        if (this.styleChangeCallback) {
            this.styleChangeCallback();
        }

        // Resize to fix canvas/viewport sync after style load
        requestAnimationFrame(() => {
            this.map?.resize();
        });
    }

    /**
     * Handle map error event
     */
    private onMapError(e: any): void {
        // Log detailed error information
        logger.error('MapDisplay', 'Map error details:', {
            error: e.error,
            sourceId: e.sourceId,
            tile: e.tile,
            type: e.type,
            target: e.target
        });

        // If the current style is a remote URL and we're hitting what looks
        // like a network failure (AJAXError / status 0 / fetch rejection),
        // fall back to the bundled offline style. Guarded so we only try once.
        if (this.shouldFallBackToOffline(e)) {
            this.hasFallenBackToOffline = true;
            const failedStyle = this.currentStyle;
            const err = e?.error;
            const detail = err ? (err.message || String(err)) : 'unknown error';
            logger.warn('MapDisplay', `Remote style/tiles unreachable (${detail}); switching to offline basemap.`);
            // Ghi mốc hỏng để lần tải trang kế tiếp vào thẳng offline.
            const hongTruocDo = storage.get<number>(this.STORAGE_KEY_REMOTE_FAIL);
            storage.set(this.STORAGE_KEY_REMOTE_FAIL, Date.now());
            // This used to fail silently -- the map would just stay on the
            // old style with no indication of why "Apply Map Style" appeared
            // to do nothing. Common causes: the browser/OS doesn't trust the
            // TLS certificate chain for the remote host (corporate proxy,
            // outdated CA bundle), the network genuinely can't reach it, or
            // the API key is invalid/not yet activated on the provider's
            // dashboard. Surface this so the user isn't left guessing -- a
            // blocking alert() was tried first but is too disruptive (freezes
            // the whole page, including automated checks, until dismissed),
            // so this uses a small auto-dismissing toast instead.
            // Chỉ báo ồn ào khi người dùng CHỦ ĐỘNG đổi style, hoặc đây là
            // lần hỏng đầu tiên. Lần hỏng lặp lại lúc tải trang thì im lặng —
            // người dùng đã biết rồi, nhắc lại mỗi lần F5 chỉ gây phiền.
            const danBao = this.doiStyleDoNguoiDung || typeof hongTruocDo !== 'number';
            if (danBao) {
                this.showMapStyleErrorToast(
                    `Could not load map style (${failedStyle.replace(/\?key=.*/, '')}). ` +
                    `Reason: ${detail}. Usually a network/TLS issue reaching the host, or an invalid/inactive API key. ` +
                    'Falling back to the offline basemap.'
                );
            }
            this.doiStyleDoNguoiDung = false;
            // Chuyển TẠM sang offline, KHÔNG lưu vào storage — trước đây
            // changeMapStyle() ghi đè style đã chọn bằng offline, khiến lựa
            // chọn Satellite bị mất sau một lần rớt mạng thoáng qua.
            this.currentStyle = this.OFFLINE_STYLE;
            this.map?.setStyle(this.OFFLINE_STYLE);
            return;
        }

        // Check for common errors and suppress non-critical ones
        if (e.error) {
            const errorMsg = e.error.message || String(e.error);

            // Suppress font loading errors (non-critical)
            if (errorMsg.includes('Could not load') && errorMsg.includes('font')) {
                logger.verbose('MapDisplay', 'Font loading error (non-critical):', errorMsg);
                return;
            }

            // Suppress tile loading errors during sprite updates (transient)
            if (errorMsg.includes('tile') || errorMsg.includes('Tile')) {
                logger.verbose('MapDisplay', 'Tile loading error (may be transient):', errorMsg);
                return;
            }
        }

        // Log other errors for debugging
        logger.error('MapDisplay', 'Map style error:', e);
    }

    /**
     * Decide whether a MapLibre error warrants swapping to the offline style.
     *
     * MapLibre surfaces a few shapes for network failures: AJAXError objects
     * with a `status` field (0 when the browser couldn't reach the host at
     * all), and generic `TypeError: Failed to fetch` for cross-origin / DNS
     * problems. We only fall back once, and only if the current style is a
     * remote URL — local styles failing usually mean a config mistake, not
     * missing internet.
     */
    private shouldFallBackToOffline(e: any): boolean {
        if (this.hasFallenBackToOffline) return false;
        if (!this.currentStyle.startsWith('http')) return false;

        // 22/12 — GỐC RỄ của "cứ F5 là báo lỗi bản đồ". Hàm này trước đây chỉ
        // xét NỘI DUNG thông báo mà không xét NGUỒN NÀO hỏng. Đo trên trang
        // thật: MapTiler trả 200 cho style, tiles, sprite và mọi ô ảnh, nhưng
        // 17 lỗi "Failed to fetch" lại đến từ chính các lớp phủ của mình
        // (vatm-kmz-proc-vvlt, -vvpk, -vvca...) — gọi thẳng URL của chúng vẫn
        // 200, tức yêu cầu chỉ bị HUỶ giữa chừng lúc đổi style. Thế là một sự
        // cố vô hại của lớp phủ kéo sập nền vệ tinh đang chạy tốt, rồi toast
        // đổ lỗi cho MapTiler vì nó in this.currentStyle.
        // Nay: lỗi mang sourceId của lớp phủ do app tự thêm thì BỎ QUA.
        const sid: string = typeof e?.sourceId === 'string' ? e.sourceId : '';
        const LA_LOP_PHU = /^(vatm-|aero-|aircraft-|route-|shapes-|vietnamese-airports)/;
        if (sid && LA_LOP_PHU.test(sid)) {
            logger.verbose('MapDisplay',
                `Bỏ qua lỗi của lớp phủ "${sid}" — không phải lỗi bản đồ nền.`);
            return false;
        }

        const err = e?.error;
        if (!err) return false;

        const status = typeof err.status === 'number' ? err.status : null;
        const message = (err.message || String(err)).toLowerCase();

        // status 0 = no response (offline / DNS / CORS preflight failure).
        // "failed to fetch" is Chromium's TypeError for the same thing.
        return (
            status === 0 ||
            message.includes('failed to fetch') ||
            message.includes('networkerror')
        );
    }

    /**
     * Handle map move event
     */
    private onMapMove(): void {
        // Override in subclass or via callback if needed
        // Used for updating position display
    }

    /**
     * Handle map moveend event
     */
    private onMapMoveEnd(): void {
        // Save the current map center to storage
        if (this.map) {
            const center = this.map.getCenter();
            storage.set(this.STORAGE_KEY_CENTER, [center.lng, center.lat]);
        }
        // Override in subclass or via callback if needed
        // Used for updating server bbox
    }

    /**
     * Handle map zoom event
     */
    private onMapZoom(): void {
        // Save the current zoom level to storage
        if (this.map) {
            const zoom = this.map.getZoom();
            storage.set(this.STORAGE_KEY_ZOOM, zoom);
        }
        // Override in subclass or via callback if needed
        // Used for updating labels and other zoom-dependent elements
    }

    /**
     * Change the map style
     * @param styleUrl - URL of the new map style
     */
    public changeMapStyle(styleUrl: string): void {
        if (!this.map) {
            logger.error('MapDisplay', 'Cannot change style: map not initialized');
            return;
        }

        try {
            logger.debug('MapDisplay', 'Changing map style to:', styleUrl);

            // Each explicit style change is a fresh attempt -- reset the
            // once-only fallback guard so a retry of the same (or another)
            // remote style reports its own failure instead of silently
            // no-op'ing because an earlier attempt already tripped it.
            this.hasFallenBackToOffline = false;
            this.doiStyleDoNguoiDung = true;
            // Người dùng bấm = thử lại ngay, bỏ thời gian chờ 10 phút.
            storage.remove(this.STORAGE_KEY_REMOTE_FAIL);

            // Save the style to storage for persistence
            storage.set(this.STORAGE_KEY_STYLE, styleUrl);
            this.currentStyle = styleUrl;

            // Change the map style
            // Note: styleChangeCallback is already called from the persistent
            // 'style.load' handler in setupEventHandlers/onStyleLoad, so we
            // only need to trigger a resize after the style settles.
            this.map.once('idle', () => {
                // Resize to fix canvas/viewport sync after style change
                this.map?.resize();
            });

            this.map.setStyle(styleUrl);

            // Hide the map style message now that a style has been selected
            this.hideMapStyleMessage();

        } catch (error) {
            logger.error('MapDisplay', 'Error changing map style:', error);
            alert(`Error changing map style: ${error instanceof Error ? error.message : 'Unknown error'}`);
        }
    }

    /**
     * Set up map style selector event handlers
     * This connects the HTML select element to the map style changing logic
     */
    /**
     * Áp dụng một giá trị kiểu bản đồ (giá trị của <option>). Trả về true nếu
     * đã áp dụng. Dùng chung cho bộ chọn trong Settings và bộ chọn ở panel
     * trái — mọi xử lý riêng (bỏ qua placeholder/custom, gắn khoá API cho URL
     * MapTiler) nằm ở đây để hai nơi không lệch nhau.
     */
    private applyStyleValue(value: string): boolean {
        if (!value || value === 'custom') {
            return false;
        }
        if (value.includes('api.maptiler.com') && value.endsWith('?key=')) {
            const apiKeyInput = document.getElementById('maptiler-api-key-input') as HTMLInputElement;
            const apiKey = apiKeyInput?.value.trim();
            if (!apiKey) {
                alert('MapTiler API key is required. Please enter your API key in Settings.');
                return false;
            }
            this.changeMapStyle(value + apiKey);
        } else {
            this.changeMapStyle(value);
        }
        return true;
    }

    /**
     * Đồng bộ lựa chọn sang bộ chọn còn lại để hai nơi luôn hiển thị cùng một
     * kiểu bản đồ. Bỏ qua nếu bộ chọn kia không có mục tương ứng (panel trái
     * cố tình không có mục "Custom Style JSON...").
     */
    private dongBoChonStyle(value: string, idDich: string): void {
        const dich = document.getElementById(idDich) as HTMLSelectElement | null;
        if (!dich) {
            return;
        }
        const co = Array.from(dich.options).some(o => o.value === value);
        if (co) {
            dich.value = value;
        }
    }

    public setupStyleSelector(): void {
        const styleSelect = document.getElementById('map-style-select-modal') as HTMLSelectElement;
        const customStyleControl = document.getElementById('custom-style-control-modal');
        const customStyleInput = document.getElementById('custom-style-url-modal') as HTMLInputElement;
        const applyCustomStyleBtn = document.getElementById('apply-custom-style-modal');
        const applyMapStyleBtn = document.getElementById('apply-map-style-btn') as HTMLButtonElement;

        if (!styleSelect) {
            logger.warn('MapDisplay', 'Map style select element not found');
            return;
        }

        // Handle style select change - only toggle custom input visibility
        styleSelect.addEventListener('change', (e) => {
            const target = e.target as HTMLSelectElement;

            if (target.value === 'custom') {
                // Show custom style input
                if (customStyleControl) {
                    customStyleControl.style.display = 'block';
                }
                // Hide apply button for predefined styles
                if (applyMapStyleBtn) {
                    applyMapStyleBtn.style.display = 'none';
                }
            } else if (target.value === '') {
                // User selected "Select a map style..." placeholder
                if (customStyleControl) {
                    customStyleControl.style.display = 'none';
                }
            } else {
                // User selected a predefined style - just hide custom input
                if (customStyleControl) {
                    customStyleControl.style.display = 'none';
                }
                // Show apply button for predefined styles
                if (applyMapStyleBtn) {
                    applyMapStyleBtn.style.display = 'block';
                }
            }
        });

        // Handle apply map style button - applies the selected style from dropdown
        if (applyMapStyleBtn) {
            applyMapStyleBtn.addEventListener('click', () => {
                if (this.applyStyleValue(styleSelect.value)) {
                    this.dongBoChonStyle(styleSelect.value, 'map-style-select-panel');
                }
            });
        }

        // Bản sao của bộ chọn kiểu bản đồ đặt ở panel trái, để đổi nhanh mà
        // không phải mở Settings. Khác bản trong Settings ở chỗ ÁP DỤNG NGAY
        // khi chọn (không có nút Apply) -- đó là mục đích đặt nó ra ngoài.
        // Dùng chung applyStyleValue() với nút Apply để hai nơi không bao giờ
        // xử lý khác nhau (ví dụ quên gắn khoá API cho URL MapTiler).
        const panelSelect = document.getElementById('map-style-select-panel') as HTMLSelectElement;
        if (panelSelect) {
            panelSelect.addEventListener('change', () => {
                if (this.applyStyleValue(panelSelect.value)) {
                    this.dongBoChonStyle(panelSelect.value, 'map-style-select-modal');
                }
            });
        }

        // Handle custom style apply button
        if (applyCustomStyleBtn) {
            applyCustomStyleBtn.addEventListener('click', () => {
                if (customStyleInput && customStyleInput.value.trim()) {
                    const customUrl = customStyleInput.value.trim();
                    this.changeMapStyle(customUrl);
                } else {
                    alert('Please enter a valid style URL.');
                }
            });
        }

        // Handle Enter key in custom style input
        if (customStyleInput) {
            customStyleInput.addEventListener('keypress', (e) => {
                if (e.key === 'Enter' && applyCustomStyleBtn) {
                    applyCustomStyleBtn.click();
                }
            });
        }

        // Handle Enter key in MapTiler API key input
        const apiKeyInput = document.getElementById('maptiler-api-key-input') as HTMLInputElement;
        if (apiKeyInput) {
            apiKeyInput.addEventListener('keypress', (e) => {
                if (e.key === 'Enter') {
                    // Try to apply the currently selected MapTiler style if one is selected
                    const currentStyle = styleSelect.value;
                    if (currentStyle.includes('api.maptiler.com')) {
                        // Trigger the apply button click instead of change event
                        if (applyMapStyleBtn) {
                            applyMapStyleBtn.click();
                        }
                    }
                }
            });
        }

        logger.debug('MapDisplay', 'Map style selector initialized');
    }


    /**
     * Hide the map style message overlay
     */
    private hideMapStyleMessage(): void {
        const messageElement = document.getElementById('map-style-message');
        if (messageElement) {
            messageElement.style.display = 'none';
            logger.verbose('MapDisplay', 'Map style message hidden');
        }
    }

    /**
     * Show a small, non-blocking, auto-dismissing banner over the map for
     * style-load failures. Deliberately NOT a blocking alert()/confirm() --
     * those freeze the entire page (including any in-progress automated
     * checks) until manually dismissed, which is disproportionate for a
     * "we fell back to the offline basemap" heads-up.
     */
    private showMapStyleErrorToast(message: string): void {
        const container = this.map?.getContainer();
        if (!container) return;

        const existing = document.getElementById('map-style-error-toast');
        if (existing) existing.remove();

        const toast = document.createElement('div');
        toast.id = 'map-style-error-toast';
        toast.textContent = message;
        toast.style.cssText = [
            'position:absolute', 'top:12px', 'left:50%', 'transform:translateX(-50%)',
            'max-width:min(560px, 90%)', 'z-index:1100', 'background:rgba(51,26,26,0.95)',
            'color:#ffffff', 'border:1px solid #ffa000', 'border-radius:8px',
            'padding:10px 36px 10px 14px', 'font-size:0.85em', 'line-height:1.4',
            'box-shadow:0 4px 12px rgba(0,0,0,0.4)'
        ].join(';');

        const closeBtn = document.createElement('button');
        closeBtn.textContent = '×';
        closeBtn.setAttribute('aria-label', 'Dismiss');
        closeBtn.style.cssText = [
            'position:absolute', 'top:4px', 'right:8px', 'background:none', 'border:none',
            'color:#ffffff', 'font-size:1.2em', 'line-height:1', 'cursor:pointer', 'padding:2px 6px'
        ].join(';');
        closeBtn.addEventListener('click', () => toast.remove());
        toast.appendChild(closeBtn);

        container.appendChild(toast);
        setTimeout(() => toast.remove(), 12000);
    }


    /**
     * Toggle map projection between mercator and globe
     */
    public toggleProjection(): void {
        if (!this.map) {
            logger.error('MapDisplay', 'Cannot toggle projection: map not initialized');
            return;
        }

        // Toggle projection
        this.currentProjection = this.currentProjection === 'mercator' ? 'globe' : 'mercator';

        // Apply new projection
        this.map.setProjection({
            type: this.currentProjection
        });

        // Save to storage
        storage.set(this.STORAGE_KEY_PROJECTION, this.currentProjection);

        logger.debug('MapDisplay', 'Map projection changed to:', this.currentProjection);
    }

    /**
     * Get the current projection type
     */
    public getProjection(): 'mercator' | 'globe' {
        return this.currentProjection;
    }

    /**
     * Get the MapLibre GL map instance
     */
    public getMap(): Map | null {
        return this.map;
    }

    /**
     * Check if map is initialized
     */
    public isInitialized(): boolean {
        return this.map !== null;
    }

    /**
     * Resize the map
     * Should be called when the container size changes
     */
    public resize(): void {
        if (this.map) {
            this.map.resize();
        }
    }

    /**
     * Get the map center
     */
    public getCenter(): [number, number] {
        if (!this.map) return this.DEFAULT_CENTER;
        const center = this.map.getCenter();
        return [center.lng, center.lat];
    }

    /**
     * Set the map center
     */
    public setCenter(lng: number, lat: number, zoom?: number): void {
        if (!this.map) return;

        const options: any = { center: [lng, lat] };
        if (zoom !== undefined) {
            options.zoom = zoom;
        }

        this.map.flyTo(options);
    }

    /**
     * Get the current zoom level
     */
    public getZoom(): number {
        if (!this.map) return this.DEFAULT_ZOOM;
        return this.map.getZoom();
    }

    /**
     * Set the zoom level
     */
    public setZoom(zoom: number): void {
        if (!this.map) return;
        this.map.setZoom(zoom);
    }

    /**
     * Zoom in by one level
     */
    public zoomIn(): void {
        if (!this.map) return;
        this.map.zoomIn();
    }

    /**
     * Zoom out by one level
     */
    public zoomOut(): void {
        if (!this.map) return;
        this.map.zoomOut();
    }

    /**
     * Pan to a specific location (animated)
     */
    public panTo(lat: number, lon: number): void {
        if (!this.map) return;
        this.map.panTo([lon, lat]);
    }

    /**
     * Get current map bounds
     * Returns [west, south, east, north] for MCRE commands
     */
    public getCurrentBounds(): number[] | null {
        if (!this.map) return null;

        const bounds = this.map.getBounds();
        const sw = bounds.getSouthWest();
        const ne = bounds.getNorthEast();

        return [sw.lng, sw.lat, ne.lng, ne.lat];
    }

    /**
     * Fit the map to bounds
     */
    public fitBounds(bounds: [[number, number], [number, number]], options?: any): void {
        if (!this.map) return;
        this.map.fitBounds(bounds, options);
    }

    /**
     * Set a callback to be invoked when the map style changes
     * @param callback - Function to call when style loads
     */
    public onStyleChange(callback: () => void): void {
        this.styleChangeCallback = callback;
    }

    /**
     * Set a callback to be invoked when the map finishes loading
     * @param callback - Function to call when map loads
     */
    public setMapLoadCallback(callback: () => void): void {
        this.mapLoadCallback = callback;

        // If map is already loaded, invoke callback immediately
        if (this.map && this.map.loaded()) {
            callback();
        }
    }

    /**
     * Destroy the map and clean up resources
     */
    public destroy(): void {
        if (this.map) {
            this.map.remove();
            this.map = null;
            this.styleChangeCallback = null;
            this.mapLoadCallback = null;
            logger.debug('MapDisplay', 'MapDisplay destroyed');
        }
    }
}
