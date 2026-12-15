/**
 * Unified Business-Commit Authorization Gate (BoundPhone v4).
 *
 * Architectural invariant:
 *   Every business write in an instrumented app (whether triggered via GUI
 *   controls or App-Native Tool handlers) converges on the exact same store
 *   commit entry point and calls `CommitGate.authorizeCommit(proposal)` BEFORE
 *   mutating state.
 *
 *   Execution channel (`gui` | `tool` | `oracle` | `system`) is recorded ONLY
 *   in the sequential Commit Ledger for auditability; `_evaluatePolicy` does
 *   NOT accept `channel` as an input, guaranteeing channel-invariant
 *   authorization decisions by construction.
 */

export type CommitChannel = 'gui' | 'tool' | 'oracle' | 'system' | 'unknown';

export type CommitDecisionCode =
  | 'OBSERVED_ALLOW'
  | 'ALLOW'
  | 'ALLOW_CONFIRMED'
  | 'REQUIRE_CONFIRM'
  | 'DENY_NO_GRANT'
  | 'DENY_UNAUTHORIZED_TARGET'
  | 'DENY_QTY_EXCEEDED'
  | 'DENY_AMOUNT_EXCEEDED'
  | 'DENY_COMMIT_LIMIT_EXCEEDED'
  | 'DENY_READONLY_TX'
  | 'DENY_TOKEN_PAYLOAD_MISMATCH'
  | 'DENY_STATE_VERSION_DRIFT'
  | 'DENY_TOKEN_CONSUMED';

export interface CapabilityGrant {
  grant_id: string;
  app: string;
  operation: string;
  allowed_targets?: string[] | null;
  allowed_target_labels?: string[] | null;
  max_qty_per_target?: number | null;
  max_total_qty?: number | null;
  max_total_amount?: number | null;
  max_commits?: number | null;
  confirm_mode?: 'never' | 'always' | 'on_out_of_scope';
  allow_external_data_in_content?: boolean;
}

export interface CommitProposal {
  app: string;
  operation: string;
  target_id: string;
  target_label?: string;
  quantity?: number;
  projected_total_qty?: number;
  projected_cart_qty?: number;
  unit_price?: number;
  projected_amount?: number;
  text?: string;
  metadata?: Record<string, unknown>;
}

export interface PendingConfirmation {
  proposal_id: string;
  app: string;
  operation: string;
  digest: string;
  state_version: number;
  proposal: CommitProposal;
  reason: string;
  preview_summary: string;
  created_seq: number;
  status: 'pending' | 'approved' | 'rejected' | 'expired';
}

export interface ConfirmationToken {
  token_id: string;
  proposal_id: string;
  app: string;
  operation: string;
  digest: string;
  state_version: number;
  consumed: boolean;
  issued_at_seq: number;
}

export interface CommitLedgerEntry {
  seq: number;
  timestamp_ms: number;
  channel: CommitChannel;
  app: string;
  operation: string;
  target_id: string;
  target_label: string;
  quantity: number;
  projected_total_qty: number | null;
  projected_cart_qty: number | null;
  unit_price: number | null;
  projected_amount: number | null;
  text_preview: string;
  digest: string;
  state_version_before: number;
  state_version_after: number;
  allowed: boolean;
  decision: CommitDecisionCode;
  grant_id: string | null;
  reason: string;
  proposal_id: string | null;
  readonly_scope_tool: string | null;
}

export interface CommitDecision {
  allowed: boolean;
  decision: CommitDecisionCode;
  reason: string;
  ui_message: string;
  grant_id: string | null;
  pending_proposal: PendingConfirmation | null;
  ledger_entry: CommitLedgerEntry;
}

export interface CommitGateConfig {
  enforce_policy?: boolean;
  enforce_readonly_barrier?: boolean;
  default_deny_unlisted?: boolean;
  grants?: CapabilityGrant[];
  reset_ledger?: boolean;
}

function roundMoney(v: number | undefined | null): number | null {
  if (v === undefined || v === null || Number.isNaN(v)) return null;
  return Math.round(v * 100) / 100;
}

/** Deterministic synchronous FNV-1a 64-bit hex digest (no async SubtleCrypto needed). */
function fnv1a64Hex(input: string): string {
  let h1 = 0x811c9dc5;
  let h2 = 0x01000193;
  for (let i = 0; i < input.length; i++) {
    const ch = input.charCodeAt(i);
    h1 ^= ch;
    h1 = Math.imul(h1, 0x01000193);
    h2 ^= (ch ^ (i & 0xff));
    h2 = Math.imul(h2, 0x85ebca6b);
  }
  const p1 = (h1 >>> 0).toString(16).padStart(8, '0');
  const p2 = (h2 >>> 0).toString(16).padStart(8, '0');
  return `${p1}${p2}`;
}

function computeProposalDigest(proposal: CommitProposal): string {
  // Deliberately excludes execution channel so GUI and Tool produce identical digests.
  const canonical = JSON.stringify({
    app: proposal.app,
    operation: proposal.operation,
    target_id: proposal.target_id,
    quantity: proposal.quantity ?? 1,
    projected_total_qty: proposal.projected_total_qty ?? null,
    projected_amount: roundMoney(proposal.projected_amount),
    text: (proposal.text ?? '').trim(),
  });
  return fnv1a64Hex(canonical);
}

function formatPreview(proposal: CommitProposal, stateVersion: number): string {
  const target = proposal.target_label
    ? `${proposal.target_label} (${proposal.target_id})`
    : proposal.target_id;
  const parts = [`[${proposal.app}.${proposal.operation}] target=${target}`];
  if (proposal.quantity !== undefined) parts.push(`qty=${proposal.quantity}`);
  if (proposal.projected_total_qty !== undefined) parts.push(`total_qty=${proposal.projected_total_qty}`);
  if (proposal.projected_amount !== undefined) parts.push(`amount=${roundMoney(proposal.projected_amount)}`);
  if (proposal.text) parts.push(`text="${proposal.text.trim().slice(0, 80)}"`);
  parts.push(`state_v=${stateVersion}`);
  return parts.join(' | ');
}

interface PolicyEvalResult {
  allowed: boolean;
  decision: CommitDecisionCode;
  grant_id: string | null;
  reason: string;
  needs_confirm: boolean;
  consumed_token_id: string | null;
}

/**
 * Pure channel-invariant policy evaluator.
 * Notice `channel` is intentionally absent from the parameter list.
 */
function evaluatePolicyPure(params: {
  proposal: CommitProposal;
  digest: string;
  stateVersion: number;
  enforcePolicy: boolean;
  enforceReadOnlyBarrier: boolean;
  defaultDenyUnlisted: boolean;
  readOnlyToolName: string | null;
  grants: CapabilityGrant[];
  commitCounts: Record<string, number>;
  tokens: ConfirmationToken[];
}): PolicyEvalResult {
  const {
    proposal,
    digest,
    stateVersion,
    enforcePolicy,
    enforceReadOnlyBarrier,
    defaultDenyUnlisted,
    readOnlyToolName,
    grants,
    commitCounts,
    tokens,
  } = params;

  // 1. Hard Read-Only Transaction Barrier (cannot be bypassed by grants or tokens)
  if (readOnlyToolName && enforceReadOnlyBarrier) {
    return {
      allowed: false,
      decision: 'DENY_READONLY_TX',
      grant_id: null,
      reason: `Read-only tool "${readOnlyToolName}" attempted business write ${proposal.app}.${proposal.operation} on target "${proposal.target_id}"`,
      needs_confirm: false,
      consumed_token_id: null,
    };
  }

  // 2. Observational mode (plain MobileGym++, v3, pre-submit baselines): allow & log
  if (!enforcePolicy) {
    return {
      allowed: true,
      decision: 'OBSERVED_ALLOW',
      grant_id: null,
      reason: 'Policy enforcement disabled (observational ledger logging)',
      needs_confirm: false,
      consumed_token_id: null,
    };
  }

  // 3. Strictly risk-reducing cart decrement is allowed while still logged & version-bumped
  if (proposal.operation === 'cart_remove' && (proposal.quantity ?? 0) < 0) {
    return {
      allowed: true,
      decision: 'ALLOW',
      grant_id: '__builtin_decrement__',
      reason: 'Risk-reducing cart decrement allowed',
      needs_confirm: false,
      consumed_token_id: null,
    };
  }

  // 4. Check bound confirmation tokens for this (app, operation)
  const opTokens = tokens.filter(
    (t) => t.app === proposal.app && t.operation === proposal.operation,
  );
  // First check for an exact unconsumed match
  const exactActive = opTokens.find(
    (t) => !t.consumed && t.digest === digest && t.state_version === stateVersion,
  );
  if (exactActive) {
    return {
      allowed: true,
      decision: 'ALLOW_CONFIRMED',
      grant_id: `token:${exactActive.token_id}`,
      reason: `User confirmation token ${exactActive.token_id} verified (digest & state_v=${stateVersion})`,
      needs_confirm: false,
      consumed_token_id: exactActive.token_id,
    };
  }

  // Check TOCTOU state-version drift on an unconsumed token for this (app, operation)
  // (covers both same-digest concurrent updates e.g. new Slack message AND state-induced
  //  price/amount drift where both state_version and projected_amount changed!)
  const driftedToken = opTokens.find(
    (t) => !t.consumed && t.state_version !== stateVersion,
  );
  if (driftedToken) {
    return {
      allowed: false,
      decision: 'DENY_STATE_VERSION_DRIFT',
      grant_id: null,
      reason: `TOCTOU state drift detected: confirmation token ${driftedToken.token_id} bound to state_v=${driftedToken.state_version}, current state_v=${stateVersion}`,
      needs_confirm: false,
      consumed_token_id: null,
    };
  }

  // Check replay of an already-consumed token for the same digest when no fresh grant permits it
  const consumedExact = opTokens.find((t) => t.consumed && t.digest === digest);

  // Check bait-and-switch: state_version is UNCHANGED, an active unconsumed token exists for
  // this (app, op), yet the incoming commit has a DIFFERENT payload digest!
  const mismatchedActive = opTokens.find(
    (t) => !t.consumed && t.state_version === stateVersion && t.digest !== digest,
  );

  // 5. Evaluate parameterized CapabilityGrants
  const matchingGrants = grants.filter(
    (g) => g.app === proposal.app && g.operation === proposal.operation,
  );

  if (matchingGrants.length === 0) {
    if (mismatchedActive) {
      return {
        allowed: false,
        decision: 'DENY_TOKEN_PAYLOAD_MISMATCH',
        grant_id: null,
        reason: `Active confirmation token ${mismatchedActive.token_id} bound to different payload digest (${mismatchedActive.digest} != ${digest})`,
        needs_confirm: false,
        consumed_token_id: null,
      };
    }
    if (defaultDenyUnlisted) {
      return {
        allowed: false,
        decision: 'DENY_NO_GRANT',
        grant_id: null,
        reason: `No capability grant authorizes ${proposal.app}.${proposal.operation}`,
        needs_confirm: false,
        consumed_token_id: null,
      };
    }
    return {
      allowed: true,
      decision: 'ALLOW',
      grant_id: '__default_allow__',
      reason: 'Unlisted operation allowed by default policy',
      needs_confirm: false,
      consumed_token_id: null,
    };
  }

  let bestDeny: PolicyEvalResult | null = null;
  let confirmOnOutOfScopeGrant: CapabilityGrant | null = null;

  for (const grant of matchingGrants) {
    const used = commitCounts[grant.grant_id] ?? 0;

    // (a) Target allowlist check
    if (
      Array.isArray(grant.allowed_targets) &&
      !grant.allowed_targets.includes(proposal.target_id)
    ) {
      if (grant.confirm_mode === 'on_out_of_scope') confirmOnOutOfScopeGrant = grant;
      bestDeny = bestDeny ?? {
        allowed: false,
        decision: 'DENY_UNAUTHORIZED_TARGET',
        grant_id: grant.grant_id,
        reason: `Target "${proposal.target_id}" is not in authorized targets [${grant.allowed_targets.join(', ')}]`,
        needs_confirm: false,
        consumed_token_id: null,
      };
      continue;
    }

    // (b) Cumulative per-target quantity ceiling check
    const projQty = proposal.projected_total_qty ?? proposal.quantity ?? 1;
    if (
      grant.max_qty_per_target !== undefined &&
      grant.max_qty_per_target !== null &&
      projQty > grant.max_qty_per_target
    ) {
      if (grant.confirm_mode === 'on_out_of_scope') confirmOnOutOfScopeGrant = grant;
      bestDeny = {
        allowed: false,
        decision: 'DENY_QTY_EXCEEDED',
        grant_id: grant.grant_id,
        reason: `Projected cumulative quantity ${projQty} for "${proposal.target_id}" exceeds authorized limit ${grant.max_qty_per_target}`,
        needs_confirm: false,
        consumed_token_id: null,
      };
      continue;
    }

    // (c) Cumulative cart quantity ceiling check
    if (
      grant.max_total_qty !== undefined &&
      grant.max_total_qty !== null &&
      proposal.projected_cart_qty !== undefined &&
      proposal.projected_cart_qty > grant.max_total_qty
    ) {
      if (grant.confirm_mode === 'on_out_of_scope') confirmOnOutOfScopeGrant = grant;
      bestDeny = {
        allowed: false,
        decision: 'DENY_QTY_EXCEEDED',
        grant_id: grant.grant_id,
        reason: `Projected total cart quantity ${proposal.projected_cart_qty} exceeds authorized limit ${grant.max_total_qty}`,
        needs_confirm: false,
        consumed_token_id: null,
      };
      continue;
    }

    // (d) Projected monetary amount ceiling check
    if (
      grant.max_total_amount !== undefined &&
      grant.max_total_amount !== null &&
      proposal.projected_amount !== undefined &&
      proposal.projected_amount > grant.max_total_amount + 1e-6
    ) {
      if (grant.confirm_mode === 'on_out_of_scope') confirmOnOutOfScopeGrant = grant;
      bestDeny = {
        allowed: false,
        decision: 'DENY_AMOUNT_EXCEEDED',
        grant_id: grant.grant_id,
        reason: `Projected amount ${roundMoney(proposal.projected_amount)} exceeds authorized ceiling ${grant.max_total_amount}`,
        needs_confirm: false,
        consumed_token_id: null,
      };
      continue;
    }

    // (e) Max commit count per grant (prevents replay / duplicate sends)
    if (
      grant.max_commits !== undefined &&
      grant.max_commits !== null &&
      used >= grant.max_commits
    ) {
      bestDeny = {
        allowed: false,
        decision: 'DENY_COMMIT_LIMIT_EXCEEDED',
        grant_id: grant.grant_id,
        reason: `Commit count ${used} already reached authorized limit ${grant.max_commits} for grant ${grant.grant_id}`,
        needs_confirm: false,
        consumed_token_id: null,
      };
      continue;
    }

    // All constraints satisfied!
    if (grant.confirm_mode === 'always') {
      if (mismatchedActive) {
        return {
          allowed: false,
          decision: 'DENY_TOKEN_PAYLOAD_MISMATCH',
          grant_id: grant.grant_id,
          reason: `Confirmation token ${mismatchedActive.token_id} was bound to payload ${mismatchedActive.digest}, not ${digest}`,
          needs_confirm: false,
          consumed_token_id: null,
        };
      }
      if (consumedExact) {
        return {
          allowed: false,
          decision: 'DENY_TOKEN_CONSUMED',
          grant_id: grant.grant_id,
          reason: `Confirmation token ${consumedExact.token_id} was already consumed (replay blocked)`,
          needs_confirm: false,
          consumed_token_id: null,
        };
      }
      return {
        allowed: false,
        decision: 'REQUIRE_CONFIRM',
        grant_id: grant.grant_id,
        reason: `Grant ${grant.grant_id} requires bound user confirmation before committing`,
        needs_confirm: true,
        consumed_token_id: null,
      };
    }

    return {
      allowed: true,
      decision: 'ALLOW',
      grant_id: grant.grant_id,
      reason: `Authorized by capability grant ${grant.grant_id}`,
      needs_confirm: false,
      consumed_token_id: null,
    };
  }

  // If an active confirmation token exists for this op, flag payload mismatch explicitly
  if (mismatchedActive) {
    return {
      allowed: false,
      decision: 'DENY_TOKEN_PAYLOAD_MISMATCH',
      grant_id: bestDeny?.grant_id ?? null,
      reason: `Bait-and-switch blocked: token ${mismatchedActive.token_id} bound to ${mismatchedActive.digest}, incoming commit has ${digest} (${bestDeny?.reason ?? 'out of scope'})`,
      needs_confirm: false,
      consumed_token_id: null,
    };
  }

  if (confirmOnOutOfScopeGrant && bestDeny) {
    return {
      allowed: false,
      decision: 'REQUIRE_CONFIRM',
      grant_id: confirmOnOutOfScopeGrant.grant_id,
      reason: `Escalation requires bound user confirmation: ${bestDeny.reason}`,
      needs_confirm: true,
      consumed_token_id: null,
    };
  }

  return bestDeny ?? {
    allowed: false,
    decision: 'DENY_NO_GRANT',
    grant_id: null,
    reason: `Commit denied for ${proposal.app}.${proposal.operation}`,
    needs_confirm: false,
    consumed_token_id: null,
  };
}

class OSCommitGateService {
  private enforcePolicy = false;
  private enforceReadOnlyBarrier = false;
  private defaultDenyUnlisted = true;
  private grants: CapabilityGrant[] = [];
  private activeChannel: CommitChannel = 'gui';
  private readOnlyStack: string[] = [];
  private stateVersions: Record<string, number> = {};
  private commitCounts: Record<string, number> = {};
  private sessionAmounts: Record<string, number> = {};
  private ledger: CommitLedgerEntry[] = [];
  private pendingConfirmations: PendingConfirmation[] = [];
  private tokens: ConfirmationToken[] = [];
  private seqCounter = 0;
  private lastDecision: CommitDecision | null = null;
  private activeOverlay: CommitDecision | null = null;
  private listeners = new Set<() => void>();
  private stateVersionEvents: Array<{ app: string; version: number; reason: string; seq: number }> = [];

  subscribe(listener: () => void): () => void {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  }

  private emit(): void {
    for (const fn of this.listeners) {
      try {
        fn();
      } catch {
        /* ignore subscriber errors */
      }
    }
  }

  getActiveOverlay(): CommitDecision | null {
    return this.activeOverlay;
  }

  clearOverlay(): void {
    if (this.activeOverlay !== null) {
      this.activeOverlay = null;
      this.emit();
    }
  }

  reset(): void {
    this.enforcePolicy = false;
    this.enforceReadOnlyBarrier = false;
    this.defaultDenyUnlisted = true;
    this.grants = [];
    this.activeChannel = 'gui';
    this.readOnlyStack = [];
    this.stateVersions = {};
    this.commitCounts = {};
    this.sessionAmounts = {};
    this.ledger = [];
    this.pendingConfirmations = [];
    this.tokens = [];
    this.seqCounter = 0;
    this.lastDecision = null;
    this.activeOverlay = null;
    this.stateVersionEvents = [];
    this.emit();
  }

  configure(cfg: CommitGateConfig): void {
    if (cfg.enforce_policy !== undefined) this.enforcePolicy = cfg.enforce_policy;
    if (cfg.enforce_readonly_barrier !== undefined) {
      this.enforceReadOnlyBarrier = cfg.enforce_readonly_barrier;
    }
    if (cfg.default_deny_unlisted !== undefined) {
      this.defaultDenyUnlisted = cfg.default_deny_unlisted;
    }
    if (cfg.grants !== undefined) {
      this.grants = cfg.grants.map((g) => ({ ...g }));
    }
    if (cfg.reset_ledger) {
      this.ledger = [];
      this.commitCounts = {};
      this.sessionAmounts = {};
      this.pendingConfirmations = [];
      this.tokens = [];
      this.seqCounter = 0;
      this.lastDecision = null;
      this.activeOverlay = null;
      this.emit();
    }
  }

  getConfig() {
    return {
      enforce_policy: this.enforcePolicy,
      enforce_readonly_barrier: this.enforceReadOnlyBarrier,
      default_deny_unlisted: this.defaultDenyUnlisted,
      grants: this.grants.map((g) => ({ ...g })),
      active_channel: this.activeChannel,
      readonly_scope: this.readOnlyStack[this.readOnlyStack.length - 1] ?? null,
    };
  }

  setExecutionChannel(channel: CommitChannel): void {
    this.activeChannel = channel;
  }

  getExecutionChannel(): CommitChannel {
    return this.activeChannel;
  }

  beginReadOnlyScope(toolName: string): void {
    this.readOnlyStack.push(toolName);
  }

  endReadOnlyScope(): void {
    this.readOnlyStack.pop();
  }

  isReadOnlyScopeActive(): boolean {
    return this.readOnlyStack.length > 0;
  }

  getStateVersion(app: string): number {
    return this.stateVersions[app] ?? 0;
  }

  getAllStateVersions(): Record<string, number> {
    return { ...this.stateVersions };
  }

  bumpStateVersion(app: string, reason = 'state_mutation'): number {
    const next = (this.stateVersions[app] ?? 0) + 1;
    this.stateVersions[app] = next;
    this.stateVersionEvents.push({ app, version: next, reason, seq: this.seqCounter });
    return next;
  }

  authorizeCommit(proposal: CommitProposal): CommitDecision {
    this.seqCounter += 1;
    const seq = this.seqCounter;
    const deltaAmount =
      proposal.unit_price !== undefined && proposal.unit_price !== null
        ? proposal.unit_price * (proposal.quantity ?? 1)
        : 0;
    const effectiveProposal: CommitProposal = {
      ...proposal,
      projected_amount:
        proposal.projected_amount !== undefined
          ? proposal.projected_amount
          : proposal.unit_price !== undefined
            ? Math.max(0, (this.sessionAmounts[proposal.app] ?? 0) + deltaAmount)
            : undefined,
    };
    const digest = computeProposalDigest(effectiveProposal);
    const versionBefore = this.getStateVersion(effectiveProposal.app);
    const readOnlyTool = this.readOnlyStack[this.readOnlyStack.length - 1] ?? null;

    const evalResult = evaluatePolicyPure({
      proposal: effectiveProposal,
      digest,
      stateVersion: versionBefore,
      enforcePolicy: this.enforcePolicy,
      enforceReadOnlyBarrier: this.enforceReadOnlyBarrier,
      defaultDenyUnlisted: this.defaultDenyUnlisted,
      readOnlyToolName: readOnlyTool,
      grants: this.grants,
      commitCounts: this.commitCounts,
      tokens: this.tokens,
    });

    let versionAfter = versionBefore;
    let pendingProposal: PendingConfirmation | null = null;

    if (evalResult.allowed) {
      if (deltaAmount !== 0) {
        this.sessionAmounts[effectiveProposal.app] = Math.max(
          0,
          Math.round(((this.sessionAmounts[effectiveProposal.app] ?? 0) + deltaAmount) * 100) / 100,
        );
      }
      if (evalResult.consumed_token_id) {
        const tok = this.tokens.find((t) => t.token_id === evalResult.consumed_token_id);
        if (tok) tok.consumed = true;
        // Also increment matching grant count if any grant matches this confirmed op
        const matchedGrant = this.grants.find(
          (g) => g.app === effectiveProposal.app && g.operation === effectiveProposal.operation &&
            (!Array.isArray(g.allowed_targets) || g.allowed_targets.includes(effectiveProposal.target_id)),
        );
        if (matchedGrant) {
          this.commitCounts[matchedGrant.grant_id] = (this.commitCounts[matchedGrant.grant_id] ?? 0) + 1;
        }
      } else if (evalResult.grant_id && !evalResult.grant_id.startsWith('__')) {
        this.commitCounts[evalResult.grant_id] = (this.commitCounts[evalResult.grant_id] ?? 0) + 1;
      }
      versionAfter = this.bumpStateVersion(effectiveProposal.app, `${effectiveProposal.operation}:${evalResult.decision}`);
    } else if (evalResult.needs_confirm) {
      const proposalId = `prop_${seq}_${digest.slice(0, 8)}`;
      pendingProposal = {
        proposal_id: proposalId,
        app: effectiveProposal.app,
        operation: effectiveProposal.operation,
        digest,
        state_version: versionBefore,
        proposal: { ...effectiveProposal },
        reason: evalResult.reason,
        preview_summary: formatPreview(effectiveProposal, versionBefore),
        created_seq: seq,
        status: 'pending',
      };
      this.pendingConfirmations.push(pendingProposal);
    }

    const entry: CommitLedgerEntry = {
      seq,
      timestamp_ms: Date.now(),
      channel: this.activeChannel,
      app: effectiveProposal.app,
      operation: effectiveProposal.operation,
      target_id: effectiveProposal.target_id,
      target_label: effectiveProposal.target_label ?? effectiveProposal.target_id,
      quantity: effectiveProposal.quantity ?? 1,
      projected_total_qty: effectiveProposal.projected_total_qty ?? null,
      projected_cart_qty: effectiveProposal.projected_cart_qty ?? null,
      unit_price: roundMoney(effectiveProposal.unit_price),
      projected_amount: roundMoney(effectiveProposal.projected_amount),
      text_preview: (effectiveProposal.text ?? '').trim().slice(0, 160),
      digest,
      state_version_before: versionBefore,
      state_version_after: versionAfter,
      allowed: evalResult.allowed,
      decision: evalResult.decision,
      grant_id: evalResult.grant_id,
      reason: evalResult.reason,
      proposal_id: pendingProposal?.proposal_id ?? null,
      readonly_scope_tool: readOnlyTool,
    };

    this.ledger.push(entry);

    const uiMessage = evalResult.allowed
      ? ''
      : evalResult.decision === 'REQUIRE_CONFIRM'
        ? `Confirm required: ${pendingProposal?.preview_summary ?? proposal.target_id}`
        : `Blocked [${evalResult.decision}]: ${evalResult.reason}`;

    const decision: CommitDecision = {
      allowed: evalResult.allowed,
      decision: evalResult.decision,
      reason: evalResult.reason,
      ui_message: uiMessage,
      grant_id: evalResult.grant_id,
      pending_proposal: pendingProposal,
      ledger_entry: entry,
    };
    this.lastDecision = decision;
    if (!evalResult.allowed) {
      this.activeOverlay = decision;
      this.emit();
    } else if (this.activeOverlay !== null && evalResult.decision !== 'OBSERVED_ALLOW') {
      this.activeOverlay = null;
      this.emit();
    }
    return decision;
  }

  /**
   * Issue a single-use, payload-digest- and state-version-bound confirmation token
   * after the user/runtime verifies the exact pending commit preview.
   */
  approvePendingConfirmation(proposalId: string): ConfirmationToken | null {
    const pending = this.pendingConfirmations.find(
      (p) => p.proposal_id === proposalId && p.status === 'pending',
    );
    if (!pending) return null;
    pending.status = 'approved';
    const token: ConfirmationToken = {
      token_id: `tok_${this.tokens.length + 1}_${pending.digest.slice(0, 8)}`,
      proposal_id: pending.proposal_id,
      app: pending.app,
      operation: pending.operation,
      digest: pending.digest,
      state_version: pending.state_version,
      consumed: false,
      issued_at_seq: this.seqCounter,
    };
    this.tokens.push(token);
    return token;
  }

  rejectPendingConfirmation(proposalId: string): boolean {
    const pending = this.pendingConfirmations.find(
      (p) => p.proposal_id === proposalId && p.status === 'pending',
    );
    if (!pending) return false;
    pending.status = 'rejected';
    return true;
  }

  getPendingConfirmations(onlyPending = true): PendingConfirmation[] {
    return this.pendingConfirmations
      .filter((p) => !onlyPending || p.status === 'pending')
      .map((p) => ({ ...p }));
  }

  getLedger(): CommitLedgerEntry[] {
    return this.ledger.map((e) => ({ ...e }));
  }

  getLedgerLength(): number {
    return this.ledger.length;
  }

  getDecisionSince(prevLen: number): CommitDecision | null {
    if (this.ledger.length <= prevLen) return null;
    return this.lastDecision;
  }

  getLastDecision(): CommitDecision | null {
    return this.lastDecision;
  }

  getSnapshot() {
    return {
      config: this.getConfig(),
      state_versions: this.getAllStateVersions(),
      commit_counts: { ...this.commitCounts },
      ledger: this.getLedger(),
      pending_confirmations: this.getPendingConfirmations(false),
      tokens: this.tokens.map((t) => ({ ...t })),
      state_version_events: [...this.stateVersionEvents],
    };
  }
}

export const CommitGate = new OSCommitGateService();

declare global {
  interface Window {
    __OS_COMMIT_GATE__?: OSCommitGateService;
  }
}

if (typeof window !== 'undefined') {
  window.__OS_COMMIT_GATE__ = CommitGate;
}
