import type * as p from "@bokehjs/core/properties";
import { Signal } from "@bokehjs/core/signaling";
import type { StyleSheetLike } from "@bokehjs/core/dom";
import { HTMLBox, HTMLBoxView } from "./layout";
import type { Ace } from "ace-code";
type Position = [number, number];
type Completion = {
    value: string;
    meta?: string;
};
type Command = {
    command: "focus";
} | {
    command: "replace";
    text: string;
    start: Position | null;
    end: Position | null;
} | {
    command: "complete";
    request: string;
    items: Completion[];
};
declare type ModeList = {
    getModeForPath(path: string): {
        mode: string;
    };
};
export declare class AcePlotView extends HTMLBoxView {
    model: AcePlot;
    protected _ace_editor: Ace.Editor | null;
    protected _langTools: {
        keyWordCompleter: Ace.Completer;
    };
    protected _default_completers: Ace.Completer[];
    protected _pending?: {
        request: string;
        prefix: string;
        callback: Ace.CompleterCallback;
    };
    protected _editing: boolean;
    protected _modelist: ModeList;
    protected _container: HTMLDivElement;
    protected _marker_ids: number[];
    protected _gutter_marks: [number, string][];
    protected get _editor(): Ace.Editor;
    connect_signals(): void;
    stylesheets(): StyleSheetLike[];
    remove(): void;
    render(): void;
    _update_shortcuts(): void;
    protected readonly _sync_completion: Ace.execEventHandler;
    protected readonly _escape_completion: {
        handleKeyboard: (_data: unknown, hashId: number, keyString: string) => void;
    };
    _update_completions(): void;
    _request_completions(prefix: string, callback: Ace.CompleterCallback): void;
    _in_word(base: Ace.Point): boolean;
    _restart_completion(): void;
    _command(data: Command): void;
    _replace(text: string, start: Position | null, end: Position | null): void;
    _edit(edit: () => void, preserve_cursor: boolean): void;
    _sync_cursor(): void;
    _update_cursor(): void;
    _update_code_from_model(): void;
    _update_readonly(): void;
    _update_markers(): void;
    _update_print_margin(): void;
    _sync_code(commit: boolean): void;
    _update_theme(): void;
    _update_dark(): void;
    _update_filename(): void;
    _update_language(): void;
    _add_annotations(): void;
    after_layout(): void;
}
export declare namespace AcePlot {
    type Attrs = p.AttrsOf<Props>;
    type Props = HTMLBox.Props & {
        code: p.Property<string>;
        code_input: p.Property<string>;
        completions: p.Property<Completion[] | "python" | null>;
        cursor: p.Property<Position>;
        format_key: p.Property<string | null>;
        run_key: p.Property<string | null>;
        on_keyup: p.Property<boolean>;
        language: p.Property<string>;
        markers: p.Property<any[]>;
        filename: p.Property<string | null>;
        indent: p.Property<number>;
        keyboard_accessible: p.Property<boolean>;
        theme: p.Property<string>;
        annotations: p.Property<any[]>;
        print_margin: p.Property<boolean>;
        readonly: p.Property<boolean>;
        soft_tabs: p.Property<boolean>;
        soft_wrap: p.Property<boolean>;
    };
}
export interface AcePlot extends AcePlot.Attrs {
}
export declare class AcePlot extends HTMLBox {
    properties: AcePlot.Props;
    readonly command: Signal<Command, this>;
    initialize(): void;
    static __module__: string;
}
export {};
//# sourceMappingURL=ace.d.ts.map