<script>
	import { onDestroy, tick } from 'svelte';
	import { browser } from '$app/environment';
	import { goto } from '$app/navigation';
	import { page } from '$app/stores';

	let open = false;
	let selected = null;
	let factors = [];
	let loading = false;
	let error = '';
	let lastSearch = null;
	let playerImageFailed = false;
	let closeButton = null;
	let modalPanel = null;

	const STRONG_SCORE = 75;
	const MODERATE_SCORE = 50;

	const isHexKey = (value) => /^[a-f0-9]{32}$/.test(value ?? '');
	const isNumber = (value) =>
		value !== null && value !== undefined && Number.isFinite(Number(value));
	const formatScore = (value) => (isNumber(value) ? Number(value).toFixed(1) : '—');
	const scoreBandInfo = (score) => {
		if (!isNumber(score)) {
			return {
				tone: 'text-slate-500 dark:text-slate-400',
				boxTone: 'border-gray-200 bg-gray-50 dark:border-white/10 dark:bg-gray-800'
			};
		}
		if (Number(score) >= STRONG_SCORE) {
			return {
				tone: 'text-positive',
				boxTone: 'border-positive/25 bg-positive/10'
			};
		}
		if (Number(score) >= MODERATE_SCORE) {
			return {
				tone: 'text-warning',
				boxTone: 'border-warning/25 bg-warning/10'
			};
		}
		return {
			tone: 'text-negative',
			boxTone: 'border-negative/25 bg-negative/10'
		};
	};
	const valueWidth = (value) => {
		if (!isNumber(value)) return 0;
		return Math.min(100, Math.max(0, Number(value) * 100));
	};
	const formatPercent = (value) => {
		if (!isNumber(value)) return '—';
		const percent = Number(value) * 100;
		return Math.abs(percent - 100) < 0.05 ? '100%' : `${percent.toFixed(1)}%`;
	};
	const formatDecimal = (value, digits = 2) =>
		isNumber(value) ? Number(value).toFixed(digits) : '—';
	const capitalize = (value) =>
		value ? value.charAt(0).toUpperCase() + value.slice(1) : '';
	const lowerFirst = (value) =>
		value ? value.charAt(0).toLowerCase() + value.slice(1) : '';

	const scoreRingCircumference = 2 * Math.PI * 15.5;
	const scoreRingOffset = (value) => {
		if (!isNumber(value)) return scoreRingCircumference;
		const clamped = Math.min(100, Math.max(0, Number(value)));
		return scoreRingCircumference * (1 - clamped / 100);
	};

	const factorLabels = {
		success_fit: 'Move success',
		level_fit: 'Club level match',
		gap: 'Squad gap',
		role_fit: 'Role fit',
		playing_time: 'Playing time',
		style: 'Style fit'
	};

	const factorDescriptions = {
		success_fit: 'Black-box model estimate of move success.',
		level_fit: 'Destination club Elo vs player Elo.',
		gap: 'PlayerElo squad-gap adjustment.',
		role_fit: 'Fit to the role at the destination club.',
		playing_time: 'Expected playing time at the club.',
		style: 'Tactical style match with the club.'
	};

	const factorTone = 'bg-slate-500 dark:bg-slate-400';
	const roleIconTone =
		'border-gray-200 bg-gray-50 text-slate-500 dark:border-white/10 dark:bg-gray-800 dark:text-slate-300';

	const roleInfo = (classification) => {
		if (classification === 'upgrade') {
			return {
				label: 'Starter',
				description: 'Would improve the starting XI.',
				iconTone: roleIconTone
			};
		}
		if (classification === 'rotation') {
			return {
				label: 'Rotation',
				description: 'Projects into the squad rotation.',
				iconTone: roleIconTone
			};
		}
		if (classification === 'deep') {
			return {
				label: 'Depth',
				description: 'Projects as squad depth.',
				iconTone: roleIconTone
			};
		}
		return {
			label: capitalize(classification) || '—',
			description: 'Role classification for this move.',
			iconTone: roleIconTone
		};
	};

	$: visibleFactors = factors
		.filter((factor) => isNumber(factor.contribution))
		.map((factor) => ({
			...factor,
			label: factorLabels[factor.factor_key] ?? factor.factor_name,
			description: factorDescriptions[factor.factor_key] ?? '',
			points: Number(factor.contribution),
			weight: isNumber(factor.weight) ? Number(factor.weight) : null,
			value: isNumber(factor.value) ? Number(factor.value) : null
		}))
		.sort((a, b) => b.points - a.points)
		.map((factor) => ({
			...factor,
			tone: factorTone
		}));

	$: topDriver = visibleFactors[0] ?? null;

	$: missingFactorNames = factors
		.filter((factor) => !isNumber(factor.contribution))
		.map((factor) => lowerFirst(factorLabels[factor.factor_key] ?? factor.factor_name));

	$: isInsufficient =
		selected?.reason?.trim().toLowerCase() === 'insufficient data';
	$: hasAffordabilityDiscount =
		selected && isNumber(selected.affordability) && Number(selected.affordability) < 0.9995;
	$: scoreBand = scoreBandInfo(selected?.score);
	$: role = isInsufficient
		? {
				label: 'Unclear',
				description: 'Squad data was incomplete, so the role classification is unreliable.',
				iconTone: roleIconTone
			}
		: roleInfo(selected?.classification);

	async function load(search) {
		const params = new URLSearchParams(search);
		const playerKey = params.get('player_key');
		const clubKey = params.get('club_key');
		if (!isHexKey(playerKey) || !isHexKey(clubKey)) {
			open = false;
			return;
		}
		open = true;
		loading = true;
		error = '';
		selected = null;
		factors = [];
		playerImageFailed = false;
		await tick();
		closeButton?.focus();
		try {
			const db = $page.data.__db;
			const selectedRows = await db.query(`
				select player_name, player_image_url, club_name, club_crest, score, fit_score,
				       affordability, classification, reason
				from src_rpt_transfer_opportunities
				where player_key = '${playerKey}'
				  and club_key = '${clubKey}'
				limit 1
			`);
			selected = selectedRows?.[0] ?? null;
			factors = await db.query(`
				select factor_key, factor_name, weight, value, contribution
				from src_rpt_transfer_opportunity_factors
				where player_key = '${playerKey}'
				  and club_key = '${clubKey}'
				order by factor_order
			`);
		} catch (err) {
			error = err?.message ?? String(err);
		}
		loading = false;
	}

	async function close() {
		open = false;
		selected = null;
		factors = [];
		if (browser) {
			await goto(window.location.pathname, {
				replaceState: true,
				noScroll: true,
				keepFocus: true
			});
		}
	}

	$: if (browser) {
		document.body.style.overflow = open ? 'hidden' : '';
	}

	onDestroy(() => {
		if (browser) document.body.style.overflow = '';
	});

	function handleKeydown(event) {
		if (!open) return;
		if (event.key === 'Escape') {
			event.preventDefault();
			close();
			return;
		}
		if (event.key !== 'Tab' || !modalPanel) return;
		const focusable = modalPanel.querySelectorAll('button, [href], [tabindex]:not([tabindex="-1"])');
		if (focusable.length === 0) return;
		const first = focusable[0];
		const last = focusable[focusable.length - 1];
		if (event.shiftKey && document.activeElement === first) {
			event.preventDefault();
			last.focus();
		} else if (!event.shiftKey && document.activeElement === last) {
			event.preventDefault();
			first.focus();
		}
	}

	$: if (browser && $page.url.search !== lastSearch) {
		lastSearch = $page.url.search;
		load($page.url.search);
	}
</script>

<svelte:window on:keydown={handleKeydown} />

{#if open}
	<div class="fixed inset-0 z-50 flex items-center justify-center p-4">
		<button
			type="button"
			aria-label="Close opportunity analysis"
			class="absolute inset-0 bg-black/50 backdrop-blur-sm"
			on:click={close}
		></button>
		<div
			bind:this={modalPanel}
			role="dialog"
			aria-modal="true"
			aria-label="Transfer opportunity analysis"
			class="relative z-10 w-full max-w-3xl overflow-hidden rounded-2xl border border-gray-200 bg-white text-gray-900 shadow-2xl dark:border-white/10 dark:bg-gray-900 dark:text-gray-50"
		>
			<div class="pretty-scrollbar max-h-[88vh] w-full overflow-x-hidden overflow-y-auto p-5 sm:p-6">
			<div class="mb-4 flex items-center justify-between gap-3">
				<div
					class="inline-flex items-center gap-2 text-[11px] font-semibold uppercase tracking-widest text-slate-600 dark:text-slate-300"
				>
					<span class="h-1.5 w-1.5 rounded-full bg-slate-400 dark:bg-slate-500"></span>
					Transfer opportunity analysis
				</div>
				<button
					bind:this={closeButton}
					type="button"
					aria-label="Close"
					class="grid h-8 w-8 place-items-center rounded-full text-slate-600 transition-colors hover:bg-gray-100 hover:text-gray-900 dark:text-slate-300 dark:hover:bg-white/10 dark:hover:text-gray-50"
					on:click={close}
				>
					✕
				</button>
			</div>

			{#if loading}
				<p class="text-sm text-slate-600 dark:text-slate-300">Loading opportunity analysis…</p>
			{:else if error}
				<p class="text-sm text-negative">{error}</p>
			{:else if !selected}
				<p class="text-sm text-slate-600 dark:text-slate-300">No recommendation found for this selection.</p>
			{:else}
				<div
					class="relative overflow-hidden rounded-2xl border border-gray-200 bg-gray-50 p-4 shadow-sm dark:border-white/10 dark:bg-gray-800 sm:p-5"
				>
					<div class="relative flex items-start gap-3 sm:gap-4">
						<div class="flex min-w-0 flex-1 flex-col gap-3">
							<div class="flex items-center gap-1.5 pr-1 sm:gap-3">
								<div
									class="grid h-14 w-14 shrink-0 place-items-center overflow-hidden rounded-full bg-white shadow-lg ring-4 ring-gray-200 dark:bg-white/10 dark:ring-white/10 sm:h-20 sm:w-20"
								>
									{#if selected.player_image_url && !playerImageFailed}
										<img
											src={selected.player_image_url}
											alt=""
											class="h-full w-full object-cover"
											on:error={() => (playerImageFailed = true)}
										/>
									{:else}
										<svg
											viewBox="0 0 24 24"
											class="h-8 w-8 text-slate-400 dark:text-slate-500 sm:h-10 sm:w-10"
											fill="currentColor"
											aria-hidden="true"
										>
											<path
												d="M12 12a4.5 4.5 0 1 0 0-9 4.5 4.5 0 0 0 0 9Zm0 2c-3.87 0-7 2.24-7 5v1h14v-1c0-2.76-3.13-5-7-5Z"
											/>
										</svg>
									{/if}
								</div>

								<div
									class="relative flex h-9 min-w-9 flex-1 items-center justify-center sm:h-11 sm:min-w-11"
									aria-hidden="true"
								>
									<div
										class="absolute inset-x-0 top-1/2 -translate-y-1/2 border-t-2 border-dashed border-gray-300 dark:border-gray-600"
									></div>
									<span
										class="relative inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-gray-200 text-slate-500 shadow-sm ring-2 ring-white dark:bg-gray-700 dark:text-slate-300 dark:ring-gray-800 sm:h-11 sm:w-11"
									>
										<svg
											viewBox="0 0 24 24"
											class="h-4 w-4 rotate-45 sm:h-6 sm:w-6"
											fill="none"
											stroke="currentColor"
											stroke-width="1.8"
											stroke-linecap="round"
											stroke-linejoin="round"
											aria-hidden="true"
										>
											<path
												d="M17.8 19.2 16 11l3.5-3.5C21 6 21.5 4 21 3c-1-.5-3 0-4.5 1.5L13 8 4.8 6.2c-.5-.1-.9.1-1.1.5l-.3.5c-.2.5-.1 1 .3 1.3L9 12l-2 3H4l-1 1 3 2 2 3 1-1v-3l3-2 3.5 5.3c.3.4.8.5 1.3.3l.5-.2c.4-.3.6-.7.5-1.2z"
											/>
										</svg>
									</span>
								</div>

								{#if selected.club_crest}
									<div
										class="grid h-14 w-14 shrink-0 place-items-center overflow-hidden rounded-full bg-white p-2.5 shadow-lg ring-4 ring-gray-200 dark:bg-white/10 dark:ring-white/10 sm:h-20 sm:w-20 sm:p-3.5"
									>
										<img
											src={selected.club_crest}
											alt=""
											class="h-full w-full object-contain"
										/>
									</div>
								{/if}
							</div>

							<div class="flex items-start justify-between gap-3 pr-1">
								<div class="flex min-w-0 items-center gap-2">
									<span
										class={`grid h-6 w-6 shrink-0 place-items-center rounded-md border sm:h-7 sm:w-7 ${role.iconTone}`}
										title={`${role.label}: ${role.description}`}
										aria-label={`${role.label}: ${role.description}`}
										role="img"
									>
										<svg
											viewBox="0 0 24 24"
											class="h-3.5 w-3.5 sm:h-4 sm:w-4"
											fill="none"
											stroke="currentColor"
											stroke-width="2"
											stroke-linecap="round"
											stroke-linejoin="round"
											aria-hidden="true"
										>
											<path
												d="M20.38 3.46 16 2a4 4 0 0 1-8 0L3.62 3.46a2 2 0 0 0-1.34 2.23l.58 3.47a1 1 0 0 0 .99.84H6v10c0 1.1.9 2 2 2h8a2 2 0 0 0 2-2V10h2.15a1 1 0 0 0 .99-.84l.58-3.47a2 2 0 0 0-1.34-2.23z"
											/>
										</svg>
									</span>
									<h2 class="min-w-0 text-base font-bold leading-tight tracking-tight sm:text-lg">
										{selected.player_name}
									</h2>
								</div>
								<h2
									class="min-w-0 text-right text-base font-semibold leading-tight tracking-tight sm:text-lg"
								>
									{selected.club_name}
								</h2>
							</div>
						</div>

						<div
							class="flex shrink-0 flex-col items-center border-l border-dashed border-gray-300 pl-3 dark:border-white/10 sm:pl-4"
						>
							<div
								class="rounded-full bg-white p-1.5 shadow-sm ring-1 ring-gray-200 dark:bg-gray-900/40 dark:ring-white/10"
							>
								<div class="relative h-16 w-16 sm:h-20 sm:w-20">
									<svg viewBox="0 0 36 36" class="h-full w-full -rotate-90" aria-hidden="true">
										<circle
											cx="18"
											cy="18"
											r="15.5"
											fill="none"
											stroke="currentColor"
											stroke-width="3"
											class="text-gray-200 dark:text-white/10"
										/>
										<circle
											cx="18"
											cy="18"
											r="15.5"
											fill="none"
											stroke="currentColor"
											stroke-width="3"
											stroke-linecap="round"
											stroke-dasharray={scoreRingCircumference}
											stroke-dashoffset={scoreRingOffset(selected.score)}
											class={scoreBand.tone}
										/>
									</svg>
									<div class="absolute inset-0 grid place-items-center">
										<span
											class={`text-lg font-bold leading-none sm:text-2xl ${scoreBand.tone}`}
										>
											{formatScore(selected.score)}
										</span>
									</div>
								</div>
							</div>
							<div
								class="mt-1.5 max-w-[76px] text-center text-[10px] font-semibold uppercase leading-tight tracking-wider text-slate-600 dark:text-slate-300"
							>
								Opportunity score
							</div>
						</div>
					</div>

					{#if isInsufficient}
						<div class="relative mt-4 rounded-xl border border-warning/25 bg-warning/10 px-3 py-2.5">
							<div class="text-xs font-semibold text-warning">Limited squad data</div>
							<p class="mt-0.5 text-xs leading-snug text-gray-900 dark:text-gray-50">
								Squad data was insufficient for this move{#if missingFactorNames.length > 0};
								{missingFactorNames.join(', ')} could not be evaluated{/if}. The score uses the
								factors it could assess.
							</p>
						</div>
					{/if}
				</div>

				<section class="mt-5">
					<div class="flex items-center justify-between gap-2">
						<h3
							class="text-[11px] font-semibold uppercase tracking-wider text-slate-600 dark:text-slate-300"
						>
							How the score is built
						</h3>
						{#if hasAffordabilityDiscount}
							<span
								class="rounded-full border border-warning/20 bg-warning/10 px-2 py-0.5 text-[10px] font-semibold text-warning"
							>
								Affordability discount
							</span>
						{:else}
							<span
								class="rounded-full border border-positive/20 bg-positive/10 px-2 py-0.5 text-[10px] font-semibold text-positive"
							>
								Fully affordable
							</span>
						{/if}
					</div>

					{#if hasAffordabilityDiscount}
						<div class="mt-2.5 flex flex-wrap items-center gap-2">
							<div
								class="rounded-xl border border-gray-200 bg-gray-50 px-3.5 py-2.5 dark:border-white/10 dark:bg-gray-800"
							>
								<div class="text-[10px] uppercase tracking-wide text-slate-600 dark:text-slate-300">
									Fit score
								</div>
								<div class="mt-0.5 text-lg font-semibold leading-tight tabular-nums">
									{formatScore(selected.fit_score)}
								</div>
							</div>
							<span class="text-slate-600 dark:text-slate-300">×</span>
							<div
								class="rounded-xl border border-gray-200 bg-gray-50 px-3.5 py-2.5 dark:border-white/10 dark:bg-gray-800"
							>
								<div class="text-[10px] uppercase tracking-wide text-slate-600 dark:text-slate-300">
									Affordability
								</div>
								<div class="mt-0.5 text-lg font-semibold leading-tight tabular-nums">
									{formatPercent(selected.affordability)}
								</div>
							</div>
							<span class="text-slate-600 dark:text-slate-300">=</span>
							<div class={`rounded-xl border px-3.5 py-2.5 ${scoreBand.boxTone}`}>
								<div class="text-[10px] uppercase tracking-wide text-slate-600 dark:text-slate-300">
									Opportunity score
								</div>
								<div
									class={`mt-0.5 text-lg font-semibold leading-tight tabular-nums ${scoreBand.tone}`}
								>
									{formatScore(selected.score)}
								</div>
							</div>
						</div>
						<p class="mt-2 text-xs leading-relaxed text-slate-600 dark:text-slate-300">
							Fit is discounted when the club's affordability ratio is below 100%.
						</p>
					{:else}
						<div
							class="mt-2.5 flex flex-wrap items-center gap-x-2 gap-y-1.5 rounded-xl border border-gray-200 bg-gray-50 px-3.5 py-2.5 text-sm dark:border-white/10 dark:bg-gray-800"
						>
							<span class="inline-flex items-baseline gap-1.5">
								<span class="text-[10px] uppercase tracking-wide text-slate-600 dark:text-slate-300">
									Fit score
								</span>
								<span class="font-semibold tabular-nums">{formatScore(selected.fit_score)}</span>
							</span>
							<span class="text-slate-600 dark:text-slate-300">×</span>
							<span class="inline-flex items-baseline gap-1.5">
								<span class="text-[10px] uppercase tracking-wide text-slate-600 dark:text-slate-300">
									Affordability
								</span>
								<span class="font-semibold tabular-nums">{formatPercent(selected.affordability)}</span>
							</span>
							<span class="text-slate-600 dark:text-slate-300">=</span>
							<span class="inline-flex items-baseline gap-1.5">
								<span class="text-[10px] uppercase tracking-wide text-slate-600 dark:text-slate-300">
									Opportunity score
								</span>
								<span class={`font-semibold tabular-nums ${scoreBand.tone}`}>
									{formatScore(selected.score)}
								</span>
							</span>
						</div>
						<p class="mt-1.5 text-xs leading-relaxed text-slate-600 dark:text-slate-300">
							The club is fully affordable, so the opportunity score equals the fit score.
						</p>
					{/if}
				</section>

				<section class="mt-5 border-t border-gray-200 dark:border-white/10 pt-4">
					<div class="flex items-baseline justify-between gap-3">
						<h3
							class="text-[11px] font-semibold uppercase tracking-wider text-slate-600 dark:text-slate-300"
						>
							What drives the fit
						</h3>
						<span
							class="rounded-full bg-gray-200/70 px-2 py-0.5 text-[10px] font-medium text-slate-600 dark:bg-white/10 dark:text-slate-300"
						>
							Fit points
						</span>
					</div>

					<p class="mt-1 text-xs leading-snug text-slate-600 dark:text-slate-300">
						{#if topDriver}
							This move is assessed across these factors, with {lowerFirst(topDriver.label)} being one of
							the most important.
						{:else}
							This move is assessed across these factors.
						{/if}
					</p>

					<div class="mt-3 grid gap-2.5 sm:grid-cols-2">
						{#each visibleFactors as factor}
							<div
								class="rounded-xl border border-gray-200 bg-gray-50 p-3 dark:border-white/10 dark:bg-gray-800"
							>
								<div class="flex items-start justify-between gap-2">
									<div class="flex min-w-0 flex-wrap items-center gap-1.5">
										<span class={`h-2.5 w-2.5 shrink-0 rounded-full ${factor.tone}`}></span>
										<span class="text-sm font-semibold leading-tight">{factor.label}</span>
									</div>
									<span
										class="shrink-0 rounded-full bg-gray-200/70 px-2 py-0.5 text-[11px] font-semibold tabular-nums text-slate-600 dark:bg-white/10 dark:text-slate-300"
									>
										{formatScore(factor.points)} pts
									</span>
								</div>
								<p
									class="mt-1.5 truncate text-xs leading-snug text-slate-600 dark:text-slate-300"
									title={factor.description}
								>
									{factor.description}
								</p>
								<div
									class="mt-2 flex items-center justify-between gap-2 text-[11px] tabular-nums text-slate-600 dark:text-slate-300"
								>
									<span>Raw weight {formatDecimal(factor.weight)}</span>
									<span>Value {formatDecimal(factor.value)}</span>
								</div>
								<div
									class="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-gray-200 dark:bg-white/10"
								>
									<div
										class={`h-1.5 rounded-full ${factor.tone}`}
										style="width: {valueWidth(factor.value)}%"
									></div>
								</div>
							</div>
						{/each}
					</div>
				</section>

				<div
					class="mt-5 border-t border-gray-200 pt-3 text-right text-[11px] text-slate-600 dark:border-white/10 dark:text-slate-300"
				>
					<span>Source: PlayerElo · CC BY 4.0</span>
				</div>
			{/if}
			</div>
		</div>
	</div>
{/if}
