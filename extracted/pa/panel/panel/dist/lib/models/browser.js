import { View } from "@bokehjs/core/view";
import { Model } from "@bokehjs/model";
export class BrowserInfoView extends View {
    initialize() {
        super.initialize();
        const info = { device_pixel_ratio: window.devicePixelRatio };
        if (window.matchMedia != null) {
            const darkModeMediaQuery = window.matchMedia("(prefers-color-scheme: dark)");
            darkModeMediaQuery.addEventListener("change", (e) => {
                this.model.dark_mode = e.matches;
            });
            info.dark_mode = darkModeMediaQuery.matches;
        }
        if (navigator != null) {
            info.language = navigator.language;
            info.webdriver = navigator.webdriver;
        }
        const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
        if (timezone != null) {
            info.timezone = timezone;
        }
        const timezone_offset = new Date().getTimezoneOffset();
        if (timezone_offset != null) {
            info.timezone_offset = timezone_offset;
        }
        try {
            const canvas = document.createElement("canvas");
            info.webgl = !!(window.WebGLRenderingContext &&
                (canvas.getContext("webgl") || canvas.getContext("experimental-webgl")));
        }
        catch (e) {
            info.webgl = false;
        }
        this.model.setv(info);
        this._has_finished = true;
        this.notify_finished();
    }
}
export class BrowserInfo extends Model {
    static __module__ = "panel.models.browser";
    constructor(attrs) {
        super(attrs);
    }
    static {
        this.prototype.default_view = BrowserInfoView;
        this.define(({ Bool, Nullable, Float, Str }) => ({
            dark_mode: [Nullable(Bool), null],
            device_pixel_ratio: [Nullable(Float), null],
            language: [Nullable(Str), null],
            timezone: [Nullable(Str), null],
            timezone_offset: [Nullable(Float), null],
            webdriver: [Nullable(Bool), null],
            webgl: [Nullable(Bool), null],
        }));
    }
}
//# sourceMappingURL=browser.js.map