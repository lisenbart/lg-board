import type * as React from 'react';

/** Internal studio status key. Frozen list — see LB.status.LINES. */
export type Status = string;
export type Phase = 'start' | 'work' | 'review' | 'client' | 'fix' | 'done' | 'paused' | 'cancelled';

export interface ButtonProps { variant?: 'default' | 'primary' | 'ghost' | 'danger'; icon?: React.ReactNode; title?: string; ariaLabel?: string; onClick?: () => void; children?: React.ReactNode }
export declare function Button(props: ButtonProps): React.ReactElement;

export interface StatusPillProps {
  /** Internal status key, e.g. "WIP · Art". */
  status: Status;
  /** 'studio' shows the key; 'client' shows one of 6 client states. Default 'studio'. */
  audience?: 'studio' | 'client';
  /** Ring that marks the task's current status inside StatusPop. */
  current?: boolean;
  /** When set, renders a button that opens StatusPop. */
  onClick?: () => void;
}
export declare function StatusPill(props: StatusPillProps): React.ReactElement;

export interface StatusPopProps {
  /** 'full' for DL / LP (whole list, grouped by phase); 'next' for performers (1–3 next steps). */
  mode?: 'full' | 'next';
  /** Which frozen list to show in 'full' mode. */
  line?: 'playables' | 'mgx';
  /** Override list (still frozen keys). */
  statuses?: Status[];
  /** The task's status now; ringed in the list. */
  current?: Status;
  /** Actions that are not statuses (e.g. "Send to client"); shown as buttons above the list. */
  actions?: string[];
  /** 'next' mode: the allowed next statuses. */
  options?: Status[];
  onPick?: (statusOrAction: string) => void;
}
export declare function StatusPop(props: StatusPopProps): React.ReactElement;

export interface DataTableColumn { key: string; label: string; align?: 'left' | 'num'; width?: number | string; muted?: boolean; strong?: boolean }
export interface DataTableRow { kind?: 'group' | 'total'; label?: string; cells?: Record<string, React.ReactNode>; tint?: 'fix' | 'start'; onClick?: () => void }
export interface DataTableProps { columns: DataTableColumn[]; rows: DataTableRow[]; style?: React.CSSProperties }
export declare function DataTable(props: DataTableProps): React.ReactElement;

export interface KpiItem { value: React.ReactNode; label: string; sep?: boolean }
export interface KpiStripProps { items: KpiItem[]; variant?: 'inline' | 'cards' }
export declare function KpiStrip(props: KpiStripProps): React.ReactElement;

export interface SegmentedItem { id: string; label: string; color?: string }
export interface SegmentedProps { items: SegmentedItem[]; value: string; onChange?: (id: string) => void; variant?: 'tabs' | 'chips'; label?: string }
/** Renders nothing for fewer than 2 items. */
export declare function Segmented(props: SegmentedProps): React.ReactElement | null;

export interface TopbarProps { title: React.ReactNode; subtitle?: React.ReactNode; month?: string; notices?: number; me?: { name: string; seat: string; initial?: string }; right?: React.ReactNode }
export declare function Topbar(props: TopbarProps): React.ReactElement;

export interface SidebarClient { id: string; name: string; color: string; lines: string[]; /** Task count shown on the client row. */ count?: number | string }
export interface SidebarProps { clients: SidebarClient[]; cabinet?: string[]; /** "client/Line" or a cabinet name. */ current?: string; /** Client ids open on load; default: the current line's client. */ open?: string[]; style?: React.CSSProperties }
export declare function Sidebar(props: SidebarProps): React.ReactElement;

export interface LoadChipProps { name: string; initial?: string; role: string; projects: number; hours: number }
export declare function LoadChip(props: LoadChipProps): React.ReactElement;

export interface EmptyStateProps { title?: string; hint?: string; action?: React.ReactNode }
export declare function EmptyState(props: EmptyStateProps): React.ReactElement;

declare global { interface Window { LB: { Button: typeof Button; StatusPill: typeof StatusPill; StatusPop: typeof StatusPop; DataTable: typeof DataTable; KpiStrip: typeof KpiStrip; Segmented: typeof Segmented; Topbar: typeof Topbar; Sidebar: typeof Sidebar; LoadChip: typeof LoadChip; EmptyState: typeof EmptyState; status: { PHASES: Phase[]; PHASE_LABEL: Record<Phase, string>; CLIENT_LABEL: Record<Phase, string>; LINES: { playables: Status[]; mgx: Status[] }; phaseOf: (s: Status) => Phase } } } }
