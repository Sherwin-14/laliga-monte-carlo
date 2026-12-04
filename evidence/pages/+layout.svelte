<script>
	import '@evidence-dev/tailwind/fonts.css';
	import './app.css';
	import { EvidenceDefaultLayout } from '@evidence-dev/core-components';
	import { onMount } from 'svelte';

	export let data;

	let lastUpdated = '';

	onMount(async () => {
		try {
			const rows = await data.__db.query('select last_updated from src_last_updated');
			lastUpdated = rows?.[0]?.last_updated ?? '';
		} catch (err) {
			console.error('last_updated query failed', err);
		}
	});
</script>

<EvidenceDefaultLayout {data} title="La Liga Forecast" builtWithEvidence=true>
	<slot slot="content" />
</EvidenceDefaultLayout>

{#if lastUpdated}
	<div class="last-updated-footer">
		Data update time: {lastUpdated}
	</div>
{/if}
