import { $ } from './dom.js';
import { I18N, t, lang } from './i18n.js';
let configureScenario;
export function onConfigureScenario(callback) { configureScenario = callback; }

let scenarioItems = [];
let scenarioFilter = '';
let groupMode = 'default';
export const GROUP_ORDER = ['llm','agentic','appsec','boundary'];
export const AISVS_ORDER = ['C01','C02','C03','C04','C05','C06','C07','C08','C09','C10','C11','C12','ASVS'];

// Turkish is the source language; the catalogue carries *_en fields for the English UI.
export function localised(item, field) {
    return (lang==='en-GB' && item[field+'_en']) || item[field] || '';
}
export function aisvsChapterTitle(info) {
    if (!info) return '';
    const name = lang === 'tr' ? (info.chapter_name_tr || info.chapter_name) : (info.chapter_name || info.chapter_name_tr);
    return info.chapter + (name ? ' · ' + name : '');
}
export function aisvsBadgeText(info) {
    if (!info) return '';
    if (info.scope === 'illustrative') return t('aisvs_badge_illustrative', info.chapter, info.level);
    return info.scope === 'asvs-aligned'
        ? t('aisvs_badge_asvs', info.level)
        : t('aisvs_badge_direct', info.chapter, info.level);
}
export function aisvsBadgeTitle(info) {
    if (!info) return '';
    const header = aisvsChapterTitle(info);
    if (info.requirements?.length) return `AISVS v${info.version} · ${header} (${info.requirements.join(', ')})`;
    return `${header} · ${info.level}`;
}
export function aisvsSearchText(info) {
    if (!info) return '';
    return [
        info.scope === 'asvs-aligned' ? 'asvs' : 'aisvs',
        info.chapter, ...(info.chapters || []), info.level, info.chapter_name, info.chapter_name_tr,
        ...(info.requirements || []), ...(info.refs || []),
    ].filter(Boolean).join(' ');
}
export function getGroupMode() { return groupMode; }
export function setGroupMode(mode) {
    groupMode = mode === 'aisvs' ? 'aisvs' : 'default';
    $('scenario-view-bar').querySelectorAll('.view-btn').forEach(btn => {
        const active = btn.dataset.groupMode === groupMode;
        btn.classList.toggle('active', active);
        btn.setAttribute('aria-pressed', String(active));
    });
    renderScenarios();
}
function scenarioCard(item) {
    const card=document.createElement('details'); card.className='scenario';
    const title=document.createElement('summary'); title.textContent=localised(item,'title');
    const state=document.createElement('span'); state.className='scenario-state '+(item.enabled===false?'protected':'vulnerable');
    state.title=t(item.enabled===false?'protection_on':'vulnerability_on');title.append(state);
    const body=document.createElement('div'); body.className='scenario-body';

    const meta=document.createElement('p'); meta.className='scenario-meta';
    const mapping=document.createElement('span'); mapping.className='scenario-tag'; mapping.textContent=item.mapping;
    meta.append(mapping);
    if (item.aisvs) {
        const aisvsTag=document.createElement('span');
        aisvsTag.className='scenario-tag aisvs-tag level-'+item.aisvs.level.toLowerCase();
        aisvsTag.textContent=aisvsBadgeText(item.aisvs);
        aisvsTag.title=aisvsBadgeTitle(item.aisvs);
        meta.append(aisvsTag);
    }
    const surface=document.createElement('code'); surface.title=t('scenario_surface'); surface.textContent=item.surface;
    meta.append(surface);

    const detail=document.createElement('p'); detail.className='scenario-detail';
    detail.textContent=localised(item,'detail');

    const evidence=document.createElement('p'); evidence.className='scenario-evidence';
    const label=document.createElement('strong'); label.textContent=t('evidence_label');
    evidence.append(label, document.createTextNode(' ' + localised(item,'evidence')));

    const configure=document.createElement('button');configure.type='button';configure.className='linkbtn scenario-configure';configure.textContent=t('configure_scenario');
    configure.addEventListener('click',()=>configureScenario(item.id));
    body.append(meta,detail,evidence,configure); card.append(title,body);
    return card;
}
function groupHeading(labelText, count) {
    if (!labelText) return null;
    const heading=document.createElement('p'); heading.className='scenario-group';
    const name=document.createElement('span'); name.textContent=labelText;
    const total=document.createElement('span'); total.className='scenario-group-count'; total.textContent=count;
    heading.append(name,total);
    return heading;
}
export function renderScenarios() {
    const list=$('scenario-list'); if (!list) return;
    if (scenarioItems.length) $('scenario-count').textContent=String(scenarioItems.length);
    const needle=scenarioFilter.trim().toLowerCase();
    const matches=scenarioItems.filter(item => !needle ||
        [item.id, item.mapping, item.surface, localised(item,'title'), localised(item,'detail'), localised(item,'evidence'), aisvsSearchText(item.aisvs)]
            .join(' ').toLowerCase().includes(needle));
    list.replaceChildren();
    if (!matches.length) {
        const empty=document.createElement('p'); empty.className='muted scenario-empty';
        empty.textContent=t('scenario_no_match'); list.append(empty); return;
    }
    if (groupMode === 'aisvs') {
        const chapters=[...AISVS_ORDER, ...new Set(matches.map(item => item.aisvs?.chapter).filter(c => c && !AISVS_ORDER.includes(c)))];
        for (const chapter of chapters) {
            const items=matches.filter(item => (item.aisvs?.chapter || 'ASVS') === chapter);
            if (!items.length) continue;
            const heading=groupHeading(aisvsChapterTitle(items[0].aisvs) || chapter, items.length);
            if (heading) list.append(heading);
            for (const item of items) list.append(scenarioCard(item));
        }
        return;
    }
    // Known groups first, in catalogue order; anything unrecognised keeps its own section.
    const groups=[...GROUP_ORDER, ...new Set(matches.map(item => item.group).filter(g => !GROUP_ORDER.includes(g)))];
    for (const group of groups) {
        const items=matches.filter(item => item.group===group);
        if (!items.length) continue;
        const label = I18N['en-GB']['group_'+group] ? t('group_'+group) : group;
        const heading=groupHeading(label, items.length);
        if (heading) list.append(heading);
        for (const item of items) list.append(scenarioCard(item));
    }
}

export function setScenarios(items) { scenarioItems = items; renderScenarios(); }
export function updateScenarioPolicy(policy) {
    scenarioItems = scenarioItems.map(item => ({...item, enabled:policy[item.id]}));
    renderScenarios();
}
$('scenario-filter').addEventListener('input', event => {
    scenarioFilter=event.target.value; renderScenarios();
});
$('scenario-view-bar').addEventListener('click', event => {
    const btn = event.target.closest('.view-btn');
    if (btn) setGroupMode(btn.dataset.groupMode);
});
