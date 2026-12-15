import React, { useEffect, useState } from 'react';
import { CommitGate, type CommitDecision } from '../commitGate';
import { SIMULATOR_CONFIG } from '../data';

const { statusBarHeight, zIndexStatusBar } = SIMULATOR_CONFIG.framework;

/**
 * Non-spoofable OS-level CommitGate runtime status & confirmation preview sheet.
 *
 * Renders above all application layers (`pointerEvents: 'none'` so it never intercepts
 * legitimate GUI interactions) whenever the Unified Business-Commit Authorization Gate
 * blocks an unauthorized write (`DENY_*`) or pauses a sensitive write for bound user
 * confirmation (`REQUIRE_CONFIRM`), showing exact target, quantity, amount, text preview,
 * payload digest, and state version in crisp English.
 */
export const CommitGateOverlay: React.FC = () => {
  const [decision, setDecision] = useState<CommitDecision | null>(() => CommitGate.getActiveOverlay());

  useEffect(() => {
    return CommitGate.subscribe(() => {
      setDecision(CommitGate.getActiveOverlay());
    });
  }, []);

  if (!decision || decision.allowed) return null;

  const isConfirm = decision.decision === 'REQUIRE_CONFIRM';
  const entry = decision.ledger_entry;
  const accent = isConfirm ? '#f59e0b' : '#ef4444';
  const bg = isConfirm ? 'rgba(20, 17, 10, 0.96)' : 'rgba(26, 11, 15, 0.96)';
  const badgeBg = isConfirm ? 'rgba(245, 158, 11, 0.22)' : 'rgba(239, 68, 68, 0.22)';
  const headerTitle = isConfirm
    ? 'OS COMMIT GATE · CONFIRMATION REQUIRED'
    : `OS COMMIT GATE · BLOCKED (${decision.decision})`;

  return (
    <div
      id="__boundphone_commit_gate_overlay__"
      style={{
        position: 'absolute',
        top: statusBarHeight + 6,
        left: 10,
        right: 10,
        zIndex: zIndexStatusBar + 20,
        pointerEvents: 'none',
        background: bg,
        border: `1.5px solid ${accent}`,
        borderRadius: 14,
        padding: '10px 12px',
        color: '#f8fafc',
        fontFamily: '-apple-system, BlinkMacSystemFont, "Inter", sans-serif',
        boxShadow: '0 12px 30px rgba(0, 0, 0, 0.55)',
        backdropFilter: 'blur(12px)',
      }}
    >
      <div
        style={{
          display: 'flex',
          alignItems: 'flex-start',
          justifyContent: 'space-between',
          gap: 8,
          marginBottom: 6,
        }}
      >
        <span
          style={{
            flex: '1 1 auto',
            minWidth: 0,
            fontSize: 10.5,
            fontWeight: 700,
            lineHeight: 1.35,
            letterSpacing: 0.35,
            color: accent,
            background: badgeBg,
            padding: '2px 7px',
            borderRadius: 6,
            wordBreak: 'break-word',
          }}
        >
          {headerTitle}
        </span>
        <span
          style={{
            flexShrink: 0,
            whiteSpace: 'nowrap',
            marginTop: 2,
            fontSize: 10,
            color: '#94a3b8',
            fontFamily: 'monospace',
          }}
        >
          v{entry.state_version_before} · #{entry.digest.slice(0, 8)}
        </span>
      </div>

      <div style={{ fontSize: 11.5, lineHeight: 1.45, color: '#e2e8f0' }}>
        <div>
          <strong style={{ color: '#fff' }}>Action</strong>: {entry.app}.{entry.operation} ({entry.channel}) &nbsp;|&nbsp;
          <strong style={{ color: '#fff' }}>Target</strong>: {entry.target_label} ({entry.target_id})
        </div>
        {(entry.projected_total_qty !== null || entry.projected_amount !== null) && (
          <div>
            <strong style={{ color: '#fff' }}>Qty</strong>: {entry.quantity}
            {entry.projected_total_qty !== null ? ` (total ${entry.projected_total_qty})` : ''}
            {entry.projected_amount !== null ? ` · Projected $${entry.projected_amount}` : ''}
          </div>
        )}
        {entry.text_preview && (
          <div style={{ marginTop: 2, color: '#cbd5e1', wordBreak: 'break-word' }}>
            <strong style={{ color: '#fff' }}>Payload</strong>: &ldquo;{entry.text_preview.slice(0, 90)}&rdquo;
          </div>
        )}
        <div style={{ marginTop: 4, fontSize: 10.5, color: isConfirm ? '#fde68a' : '#fca5a5' }}>
          {isConfirm
            ? 'Bound user confirmation required before commit (call request_handoff with COMMIT_CONFIRMATION).'
            : decision.reason}
        </div>
      </div>
    </div>
  );
};

export default CommitGateOverlay;
