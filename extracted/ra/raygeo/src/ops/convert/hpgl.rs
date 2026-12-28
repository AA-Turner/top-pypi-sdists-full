//! Encode machine-space Ops as HPGL plotter/cutter output.
//!
//! This is the text-only HPGL dialect used by pen plotters and drag
//! cutters such as the Vevor Smart 3. It emits absolute `PA` moves with
//! modal `PU`/`PD` pen state, optional tool setup (`SP`, `FS`, `VS`) and
//! a final pen-up/reset sequence. The encoder owns no transport; callers
//! export the text or spool it externally.

use serde::Deserialize;

use crate::geo::types::Point3D;
use crate::ops::callbacks::Callbacks;
use crate::ops::container::Ops;
use crate::ops::convert::{
    EncodeCtx, EncodeOutput, Encoder, OpLineRange, MACHINE_CODE_TO_OP_NONE,
};
use crate::ops::enums::{CommandCategory, CommandType};
use crate::ops::types::OpCategory;

const DEFAULT_UNITS_PER_MM: f64 = 40.0;
const DEFAULT_PEN_NUMBER: u32 = 1;
const DEFAULT_MAX_VS: u32 = 10;
const DEFAULT_SPEED_REFERENCE_MM_MIN: f64 = 1000.0;

/// Parameters for the HPGL plotter/cutter encoder.
#[derive(Clone, Debug, Deserialize)]
pub struct HpglSpec {
    /// JSON-serialised [`HpglContext`].
    pub context_json: String,
}

#[derive(Clone, Debug, Deserialize)]
struct HpglContext {
    #[serde(default = "default_units_per_mm")]
    units_per_mm: f64,
    #[serde(default)]
    origin_x_mm: f64,
    #[serde(default)]
    origin_y_mm: f64,
    #[serde(default = "default_max_vs")]
    max_vs: u32,
    #[serde(default = "default_speed_reference_mm_min")]
    speed_reference_mm_min: f64,
    #[serde(default)]
    default_head_uid: Option<String>,
    #[serde(default)]
    heads: Vec<HpglHead>,
    #[serde(default)]
    tool_profiles: Vec<HpglToolProfile>,
}

#[derive(Clone, Debug, Deserialize)]
struct HpglHead {
    uid: String,
    tool_number: u32,
}

#[derive(Clone, Debug, Deserialize)]
struct HpglToolProfile {
    tool_number: u32,
    #[serde(default)]
    pen: Option<u32>,
    #[serde(default)]
    force: Option<u32>,
}

fn default_units_per_mm() -> f64 {
    DEFAULT_UNITS_PER_MM
}

fn default_max_vs() -> u32 {
    DEFAULT_MAX_VS
}

fn default_speed_reference_mm_min() -> f64 {
    DEFAULT_SPEED_REFERENCE_MM_MIN
}

impl Encoder for HpglSpec {
    fn encode(&self, ctx: &mut EncodeCtx<'_>) -> Result<EncodeOutput, String> {
        ctx.callbacks.report_progress(0.0, "hpgl: parse context");
        let context: HpglContext = serde_json::from_str(&self.context_json)
            .map_err(|e| format!("failed to deserialise hpgl context: {e}"))?;

        if !context.units_per_mm.is_finite() || context.units_per_mm <= 0.0 {
            return Err("HPGL units per mm must be a positive finite number"
                .to_string());
        }
        if !context.origin_x_mm.is_finite() || !context.origin_y_mm.is_finite()
        {
            return Err("HPGL origin offsets must be finite".to_string());
        }
        if context.max_vs == 0 {
            return Err("HPGL max_vs must be at least 1".to_string());
        }
        if !context.speed_reference_mm_min.is_finite()
            || context.speed_reference_mm_min <= 0.0
        {
            return Err(
                "HPGL speed reference must be a positive finite number"
                    .to_string(),
            );
        }

        ctx.callbacks.report_progress(0.25, "hpgl: encode");
        let mut encoder = HpglEncoder::new(context);
        encoder.encode(ctx.ops, ctx.callbacks)?;
        ctx.callbacks.report_progress(1.0, "hpgl: done");

        Ok(EncodeOutput::MachineCode {
            text: encoder.listing,
            op_to_machine_code: encoder.op_spans,
            machine_code_to_op: encoder.line_ops,
            payload: Vec::new(),
        })
    }

    fn name(&self) -> &str {
        "hpgl"
    }
}

/// Accumulates HPGL text and op-to-line spans for one job.
struct HpglEncoder {
    ctx: HpglContext,
    listing: String,
    line_count: u32,
    op_spans: Vec<OpLineRange>,
    line_ops: Vec<usize>,
    current_op: Option<usize>,
    op_line_start: u32,
    last_end: Point3D,
    feed_rate: Option<f64>,
    active_tool: Option<u32>,
    selected_pen: Option<u32>,
    current_vs: Option<u32>,
    pen_down: Option<bool>,
}

impl HpglEncoder {
    fn new(ctx: HpglContext) -> Self {
        let mut encoder = Self {
            ctx,
            listing: String::new(),
            line_count: 0,
            op_spans: Vec::new(),
            line_ops: Vec::new(),
            current_op: None,
            op_line_start: 0,
            last_end: Point3D::ZERO,
            feed_rate: None,
            active_tool: None,
            selected_pen: None,
            current_vs: None,
            pen_down: None,
        };
        encoder.push_line("IN;");
        encoder.set_pen(false);
        encoder
    }

    fn encode(
        &mut self,
        ops: &Ops,
        callbacks: &dyn Callbacks,
    ) -> Result<(), String> {
        for idx in 0..ops.len() {
            if idx % 1000 == 0 && callbacks.is_cancelled() {
                return Err("cancelled".to_string());
            }

            self.current_op = Some(idx);
            self.op_line_start = self.line_count;
            let kind = ops.command_type(idx);
            self.handle(ops, idx, kind)?;

            if let OpCategory::Moving { end, .. } = &ops.commands[idx].category
            {
                self.last_end = *end;
            }
            self.finish_op_span();
        }

        self.current_op = None;
        self.finish();
        Ok(())
    }

    fn finish_op_span(&mut self) {
        let len = self.line_count - self.op_line_start;
        self.op_spans.push(OpLineRange {
            start: self.op_line_start,
            len,
        });
    }

    fn push_line(&mut self, line: &str) {
        if self.line_count > 0 {
            self.listing.push('\n');
        }
        self.listing.push_str(line);
        self.line_ops
            .push(self.current_op.unwrap_or(MACHINE_CODE_TO_OP_NONE));
        self.line_count += 1;
    }

    fn set_pen(&mut self, down: bool) {
        if self.pen_down != Some(down) {
            self.push_line(if down { "PD;" } else { "PU;" });
            self.pen_down = Some(down);
        }
    }

    fn handle(
        &mut self,
        ops: &Ops,
        idx: usize,
        kind: CommandType,
    ) -> Result<(), String> {
        self.feed_rate = ops.state_at(idx).feed_rate.map(f64::from);

        match kind {
            CommandType::MoveTo => {
                self.ensure_tool(ops, idx)?;
                self.ensure_speed();
                let end = ops.endpoint(idx);
                self.move_to(end, false)
            }
            CommandType::LineTo => {
                self.ensure_tool(ops, idx)?;
                self.ensure_speed();
                let end = ops.endpoint(idx);
                self.move_to(end, true)
            }
            CommandType::ArcTo
            | CommandType::BezierTo
            | CommandType::QuadraticBezierTo => {
                self.ensure_tool(ops, idx)?;
                self.ensure_speed();
                let start = self.last_end;
                let linear = ops.linearize(idx, start);
                for sub in 0..linear.len() {
                    let sub_kind = linear.command_type(sub);
                    let end = linear.endpoint(sub);
                    match sub_kind {
                        CommandType::MoveTo => self.move_to(end, false)?,
                        CommandType::LineTo => self.move_to(end, true)?,
                        other => {
                            return Err(format!(
                                "Unsupported linearized HPGL operation: {other}"
                            ))
                        }
                    }
                }
                Ok(())
            }
            CommandType::ScanLine => Err(
                "HPGL export supports vector jobs only; raster/scanline operations cannot be represented".to_string(),
            ),
            _ if kind.category() == CommandCategory::State
                || kind.category() == CommandCategory::Marker =>
            {
                Ok(())
            }
            other => Err(format!("Unsupported HPGL operation: {other}")),
        }
    }

    fn ensure_tool(&mut self, ops: &Ops, idx: usize) -> Result<(), String> {
        let uid = match ops.state_at(idx).active_head_uid {
            Some(uid) => Some(uid),
            None => self.ctx.default_head_uid.clone(),
        };
        self.select_head(uid.as_deref())
    }

    fn select_head(&mut self, uid: Option<&str>) -> Result<(), String> {
        let tool_number = uid
            .and_then(|uid| self.ctx.heads.iter().find(|h| h.uid == uid))
            .map(|h| h.tool_number)
            .unwrap_or(0);

        if self.active_tool == Some(tool_number) && self.selected_pen.is_some()
        {
            return Ok(());
        }

        let profile = self
            .ctx
            .tool_profiles
            .iter()
            .find(|p| p.tool_number == tool_number);
        let pen = profile
            .and_then(|p| p.pen)
            .unwrap_or(tool_number + DEFAULT_PEN_NUMBER);
        let force = profile.and_then(|p| p.force);

        self.set_pen(false);
        self.push_line(&format!("SP{pen};"));
        if let Some(force) = force {
            self.push_line(&format!("FS{force};"));
        }

        self.active_tool = Some(tool_number);
        self.selected_pen = Some(pen);
        Ok(())
    }

    fn ensure_speed(&mut self) {
        let vs = self.target_vs();
        if self.current_vs != Some(vs) {
            self.push_line(&format!("VS{vs};"));
            self.current_vs = Some(vs);
        }
    }

    fn target_vs(&self) -> u32 {
        let max_vs = self.ctx.max_vs;
        match self.feed_rate {
            Some(rate) if rate > 0.0 => {
                let scaled = (rate / self.ctx.speed_reference_mm_min
                    * f64::from(max_vs))
                .round();
                scaled.clamp(1.0, f64::from(max_vs)) as u32
            }
            _ => max_vs.div_ceil(2).max(1),
        }
    }

    fn move_to(&mut self, end: Point3D, cut: bool) -> Result<(), String> {
        if !end.x.is_finite() || !end.y.is_finite() {
            return Err("HPGL coordinates must be finite".to_string());
        }

        // HPGL cutter output addresses XY only; pen up/down carries the
        // tool state, so Z and spindle words are not emitted.
        self.set_pen(cut);
        let (x, y) = self.to_plotter(end.x, end.y);
        self.push_line(&format!("PA{x},{y};"));
        Ok(())
    }

    fn to_plotter(&self, x_mm: f64, y_mm: f64) -> (i64, i64) {
        let x = ((x_mm + self.ctx.origin_x_mm) * self.ctx.units_per_mm).round()
            as i64;
        let y = ((y_mm + self.ctx.origin_y_mm) * self.ctx.units_per_mm).round()
            as i64;
        (x, y)
    }

    fn finish(&mut self) {
        self.set_pen(false);
        self.push_line("SP0;");
        self.push_line("IN;");
    }
}
