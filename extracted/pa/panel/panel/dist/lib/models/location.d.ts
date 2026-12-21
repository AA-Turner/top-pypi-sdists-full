import type * as p from "@bokehjs/core/properties";
import { View } from "@bokehjs/core/view";
import { Model } from "@bokehjs/model";
export declare class LocationView extends View {
    model: Location;
    _hash_listener: any;
    _popstate_listener: any;
    private _idle_ready;
    private _idle_connected;
    private _from_history;
    private _flush_scheduled;
    private _reload_pending;
    private _pending;
    initialize(): void;
    connect_signals(): void;
    remove(): void;
    private _ensure_idle_gate;
    get url(): string;
    private _resolve;
    private _push_url;
    private _write_url;
    private _schedule_write;
    update(change: string): void;
}
export declare namespace Location {
    type Attrs = p.AttrsOf<Props>;
    type Props = Model.Props & {
        href: p.Property<string>;
        hostname: p.Property<string>;
        pathname: p.Property<string>;
        protocol: p.Property<string>;
        port: p.Property<string>;
        search: p.Property<string>;
        hash: p.Property<string>;
        reload: p.Property<boolean>;
        replace: p.Property<boolean>;
        navigation: p.Property<number>;
    };
}
export interface Location extends Location.Attrs {
}
export declare class Location extends Model {
    properties: Location.Props;
    static __module__: string;
    constructor(attrs?: Partial<Location.Attrs>);
}
//# sourceMappingURL=location.d.ts.map