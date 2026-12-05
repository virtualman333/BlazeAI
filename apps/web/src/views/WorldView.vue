<template>
  <div class="h-screen w-screen flex flex-col bg-ink-950 text-gray-200 overflow-hidden">
    <!-- ── 顶栏 ───────────────────────────────────────────── -->
    <header
      class="relative z-30 h-[60px] shrink-0 flex items-center gap-3 px-4 border-b border-white/[0.06] bg-ink-900/80 backdrop-blur-xl"
    >
      <RouterLink
        to="/"
        class="group w-8 h-8 grid place-items-center rounded-lg text-gray-500 hover:text-white hover:bg-white/[0.07] transition-colors"
        title="返回工作台"
      >
        <svg viewBox="0 0 24 24" class="w-4 h-4" fill="none">
          <path d="M14.5 6 9 12l5.5 6" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" />
        </svg>
      </RouterLink>

      <div class="flex items-center gap-2 pl-1 pr-4 border-r border-white/[0.07]">
        <span class="text-[13px] font-medium tracking-tight text-white">World Studio</span>
        <span class="text-[9px] font-medium px-1.5 py-[2px] rounded-full bg-cyan-400/10 text-cyan-300/90 border border-cyan-400/20">
          BETA
        </span>
      </div>

      <div class="flex-1 flex justify-center min-w-0">
        <div
          class="w-full max-w-[640px] flex items-center gap-2 rounded-xl border border-white/[0.08] bg-white/[0.035] pl-3 pr-1.5 py-1.5 transition-all duration-200 focus-within:border-cyan-400/35 focus-within:bg-white/[0.055] focus-within:shadow-[0_0_0_4px_rgba(34,211,238,0.06)]"
        >
          <svg viewBox="0 0 24 24" class="w-4 h-4 shrink-0 text-cyan-300/70" fill="none">
            <path
              d="m12 4 1.5 3.7L17 9.2l-3.5 1.5L12 14.4l-1.5-3.7L7 9.2l3.5-1.5L12 4Z M18 15.2l.7 1.7 1.7.7-1.7.7-.7 1.7-.7-1.7-1.7-.7 1.7-.7.7-1.7Z"
              stroke="currentColor"
              stroke-width="1.4"
              stroke-linejoin="round"
            />
          </svg>
          <input
            v-model="prompt"
            placeholder="描述想要的世界：黄昏的日式茶室、木格栅与榻榻米"
            class="flex-1 min-w-0 bg-transparent text-[12.5px] text-gray-100 placeholder:text-gray-500 outline-none"
            @keyup.enter="createProject"
          />
          <div class="flex items-center gap-0.5 p-0.5 rounded-lg bg-black/40 border border-white/[0.06] shrink-0">
            <button
              v-for="q in qualityOptions"
              :key="q.value"
              class="h-6 px-2 rounded-[6px] text-[11px] transition-colors"
              :class="quality === q.value ? 'bg-white/[0.12] text-white' : 'text-gray-500 hover:text-gray-300'"
              @click="quality = q.value"
            >
              {{ q.label }}
            </button>
          </div>
          <button
            class="h-8 px-3.5 rounded-lg bg-white text-gray-900 text-[12px] font-medium hover:bg-gray-100 disabled:opacity-30 disabled:cursor-not-allowed transition-colors shrink-0 flex items-center gap-1.5"
            :disabled="busy || prompt.trim().length < 2"
            @click="createProject"
          >
            <svg v-if="busy" class="w-3.5 h-3.5 animate-spin" viewBox="0 0 24 24" fill="none">
              <circle cx="12" cy="12" r="8" stroke="currentColor" stroke-width="2.4" stroke-opacity="0.25" />
              <path d="M12 4a8 8 0 0 1 8 8" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" />
            </svg>
            {{ busy ? '生成中' : '生成' }}
          </button>
        </div>
      </div>

      <div class="flex items-center gap-2 pl-3 ml-auto shrink-0">
        <div
          class="h-8 flex items-center gap-2 px-2.5 rounded-lg border border-white/[0.07] bg-white/[0.03]"
          title="可用积分"
        >
          <svg viewBox="0 0 24 24" class="w-3.5 h-3.5 text-amber-300/80" fill="none">
            <circle cx="12" cy="12" r="7.5" stroke="currentColor" stroke-width="1.5" />
            <path d="M12 8v8M9.6 10.2h3.3a1.6 1.6 0 0 1 0 3.2H9.6" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
          </svg>
          <span class="text-[12px] font-mono text-white tabular-nums">{{ credits.toLocaleString() }}</span>
          <span class="text-[10px] text-gray-500">积分</span>
        </div>
      </div>
    </header>

    <div class="flex-1 flex min-h-0">
      <!-- ── 左栏 ─────────────────────────────────────────── -->
      <aside class="w-[292px] shrink-0 flex flex-col min-h-0 border-r border-white/[0.06] bg-ink-900">
        <div class="p-3 pb-2">
          <div class="flex p-1 rounded-xl bg-white/[0.035] border border-white/[0.06]">
            <button
              v-for="t in leftTabs"
              :key="t.value"
              class="flex-1 h-7 rounded-lg text-[11.5px] transition-all"
              :class="
                leftTab === t.value
                  ? 'bg-white/[0.09] text-white shadow-sm'
                  : 'text-gray-500 hover:text-gray-300'
              "
              @click="leftTab = t.value"
            >
              {{ t.label }}
              <span class="ml-1 text-[10px] tabular-nums" :class="leftTab === t.value ? 'text-gray-400' : 'text-gray-600'">
                {{ t.value === 'demo' ? demos.length : projects.length }}
              </span>
            </button>
          </div>
        </div>

        <div class="flex-1 min-h-0 overflow-y-auto scroll-dark px-3 pb-3">
          <!-- 示例 -->
          <template v-if="leftTab === 'demo'">
            <div class="flex items-center justify-between px-1 pb-2">
              <span class="text-[10px] tracking-[0.14em] uppercase text-gray-500">内置重建资产</span>
              <span class="text-[9px] px-1.5 py-[1px] rounded-full bg-emerald-400/10 text-emerald-300/80 border border-emerald-400/15">
                免费
              </span>
            </div>
            <div class="grid grid-cols-2 gap-2">
              <button
                v-for="(d, i) in demos"
                :key="d.key"
                class="group relative aspect-[4/3] rounded-xl overflow-hidden border border-white/[0.07] bg-ink-850 text-left disabled:opacity-50 animate-rise"
                :style="{ animationDelay: `${Math.min(i, 8) * 30}ms` }"
                :disabled="busy"
                @click="openDemo(d.key)"
              >
                <img
                  v-if="d.preview_url"
                  :src="assetUrl(d.preview_url)"
                  class="absolute inset-0 w-full h-full object-cover opacity-80 transition-all duration-500 group-hover:opacity-100 group-hover:scale-[1.06]"
                  alt=""
                  loading="lazy"
                />
                <div
                  v-else
                  class="absolute inset-0 grid place-items-center bg-gradient-to-br from-ink-700 via-ink-800 to-ink-850"
                >
                  <span class="text-[10px] tracking-widest text-gray-500">{{ d.format.toUpperCase() }}</span>
                </div>
                <div class="absolute inset-0 bg-gradient-to-t from-black/90 via-black/20 to-transparent" />
                <div class="absolute inset-x-0 bottom-0 p-2">
                  <div class="text-[11px] font-medium text-white/95 truncate">{{ d.name }}</div>
                  <div class="text-[9px] text-white/40 truncate">
                    {{ d.view_count ? `${d.view_count} 视角` : '单视角' }} · {{ d.format.toUpperCase() }}
                  </div>
                </div>
                <div
                  class="absolute inset-0 rounded-xl ring-1 ring-inset ring-white/0 group-hover:ring-white/15 transition-all"
                />
              </button>
            </div>
            <div v-if="!demos.length" class="text-[11px] text-gray-500 px-1 py-6 text-center">示例加载中…</div>
            <p class="mt-3 px-1 text-[10px] leading-relaxed text-gray-500">
              示例为 atlasWeb 真实重建资产，点开即可免费漫游，含完整机位与计费链路。
            </p>
          </template>

          <!-- 项目 -->
          <template v-else>
            <div class="flex items-center justify-between px-1 pb-2">
              <span class="text-[10px] tracking-[0.14em] uppercase text-gray-500">我的场景</span>
              <span class="text-[10px] text-gray-600 tabular-nums">{{ projects.length }}</span>
            </div>
            <div class="space-y-1">
              <button
                v-for="p in projects"
                :key="p.id"
                class="group w-full flex items-center gap-2.5 p-2 rounded-xl border text-left transition-colors"
                :class="
                  project?.id === p.id
                    ? 'border-white/[0.13] bg-white/[0.06]'
                    : 'border-transparent hover:bg-white/[0.035]'
                "
                @click="openProject(p.id)"
              >
                <img
                  v-if="p.preview_url"
                  :src="assetUrl(p.preview_url)"
                  class="w-11 h-9 rounded-lg object-cover bg-ink-800 shrink-0"
                  alt=""
                  loading="lazy"
                />
                <div
                  v-else
                  class="w-11 h-9 rounded-lg bg-gradient-to-br from-ink-700 to-ink-800 grid place-items-center shrink-0"
                >
                  <span class="text-[9px] text-gray-500">3D</span>
                </div>
                <div class="min-w-0 flex-1">
                  <div class="text-[11.5px] font-medium text-gray-200 truncate">{{ p.name }}</div>
                  <div class="mt-0.5 text-[9.5px] text-gray-500">
                    v{{ p.revision }} · {{ p.view_count }} 视图 · {{ p.credits_spent }} 积分
                  </div>
                </div>
                <span
                  v-if="project?.id === p.id"
                  class="w-1.5 h-1.5 rounded-full bg-cyan-400 shadow-[0_0_8px_rgba(34,211,238,0.8)]"
                />
              </button>
              <div v-if="!projects.length" class="px-1 py-8 text-center">
                <div class="text-[11px] text-gray-500">还没有场景</div>
                <div class="mt-1 text-[10px] text-gray-600">在上方输入提示词，或从示例开始</div>
              </div>
            </div>
          </template>
        </div>

        <!-- 机位 -->
        <section
          v-if="project"
          class="shrink-0 max-h-[46%] flex flex-col min-h-0 border-t border-white/[0.06]"
        >
          <div class="px-3 h-9 flex items-center justify-between shrink-0">
            <span class="text-[10px] tracking-[0.14em] uppercase text-gray-500">机位</span>
            <span class="text-[10px] text-gray-500 tabular-nums">
              <span class="text-gray-300">{{ enabledCount }}</span> / {{ project.views.length }} 启用
            </span>
          </div>
          <div class="flex-1 min-h-0 overflow-y-auto scroll-dark px-2 pb-2">
            <div
              v-for="v in project.views"
              :key="v.id"
              class="group flex items-center gap-2 px-1.5 py-[5px] rounded-lg cursor-default transition-colors"
              :class="hoverView === v.id ? 'bg-white/[0.06]' : 'hover:bg-white/[0.03]'"
              @mouseenter="hoverView = v.id"
              @mouseleave="hoverView = ''"
            >
              <button
                class="w-3.5 h-3.5 shrink-0 rounded-[4px] border grid place-items-center transition-colors"
                :class="v.enabled ? 'border-cyan-400/60 bg-cyan-400/20' : 'border-white/20 hover:border-white/40'"
                :title="v.enabled ? '停用该机位' : '启用该机位'"
                @click.stop="toggleView(v)"
              >
                <svg v-if="v.enabled" viewBox="0 0 12 12" class="w-2.5 h-2.5 text-cyan-300" fill="none">
                  <path d="m2.5 6.2 2.2 2.2 4.8-5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" />
                </svg>
              </button>
              <img
                v-if="v.image_url"
                :src="assetUrl(v.image_url)"
                class="w-9 h-6 rounded object-cover bg-ink-800 shrink-0"
                alt=""
                loading="lazy"
              />
              <span
                v-else
                class="w-9 h-6 rounded grid place-items-center bg-ink-800/80 shrink-0"
              >
                <span
                  class="w-1.5 h-1.5 rounded-full"
                  :class="v.kind === 'input' ? 'bg-sky-400' : 'bg-amber-400'"
                />
              </span>
              <span class="flex-1 min-w-0 text-[11px] text-gray-300 truncate" :class="!v.enabled && 'opacity-40'">
                {{ v.label }}
              </span>
              <button
                class="text-[10px] text-cyan-300/80 hover:text-cyan-200 opacity-0 group-hover:opacity-100 transition-opacity shrink-0"
                @click.stop="gotoPose(v.pose)"
              >
                定位
              </button>
            </div>

            <div v-if="project.keyframes.length" class="mt-2 pt-2 border-t border-white/[0.05]">
              <div class="px-1.5 pb-1 text-[9.5px] tracking-wide text-gray-600">待生成 {{ project.keyframes.length }}</div>
              <div
                v-for="k in project.keyframes"
                :key="k.id"
                class="group flex items-center gap-2 px-1.5 py-[5px] rounded-lg hover:bg-white/[0.03]"
              >
                <span class="w-3.5 grid place-items-center shrink-0">
                  <span class="w-1.5 h-1.5 rounded-full bg-gray-600 ring-2 ring-gray-700/40" />
                </span>
                <span class="flex-1 text-[11px] text-gray-400 truncate">{{ k.label }}</span>
                <button
                  class="text-[10px] text-gray-500 hover:text-cyan-300 opacity-0 group-hover:opacity-100 transition-opacity"
                  @click.stop="gotoPose(k.pose)"
                >
                  定位
                </button>
              </div>
            </div>
          </div>
          <div class="p-2 shrink-0 border-t border-white/[0.05]">
            <button
              class="w-full h-8 rounded-lg border border-white/[0.08] text-[11px] text-gray-400 hover:text-white hover:bg-white/[0.05] hover:border-white/20 transition-colors flex items-center justify-center gap-1.5"
              @click="addKeyframe"
            >
              <svg viewBox="0 0 24 24" class="w-3.5 h-3.5" fill="none">
                <path d="M12 6v12M6 12h12" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" />
              </svg>
              记录当前机位
              <span class="text-[9px] text-gray-600">免费</span>
            </button>
          </div>
        </section>
      </aside>

      <!-- ── 视口 ─────────────────────────────────────────── -->
      <main ref="viewportEl" class="relative flex-1 min-w-0 world-canvas-bg overflow-hidden">
        <canvas ref="canvasEl" class="absolute inset-0 w-full h-full block" />
        <div class="absolute inset-0 vignette pointer-events-none" />
        <div class="absolute inset-x-0 bottom-0 h-[190px] bg-gradient-to-t from-black/55 via-black/15 to-transparent pointer-events-none" />

        <!-- 左上 HUD -->
        <div class="absolute top-3 left-3 flex flex-col gap-2 pointer-events-none">
          <div v-if="cloud" class="glass rounded-xl px-3 py-2 text-[10.5px] animate-fade">
            <div class="flex items-center gap-2">
              <span class="w-1.5 h-1.5 rounded-full bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.8)]" />
              <span class="text-[11px] font-medium text-white/90 max-w-[180px] truncate">{{ project?.name }}</span>
              <span class="text-[9px] px-1.5 py-[1px] rounded bg-white/[0.08] text-gray-300 font-mono">
                {{ cloud.format.toUpperCase() }}
              </span>
            </div>
            <div class="mt-1 text-gray-400 font-mono tabular-nums text-[10px]">
              {{ cloud.source.toLocaleString() }} 点 · 渲染 {{ cloud.count.toLocaleString() }} · R
              {{ cloud.bounds.radius.toFixed(2) }}m
              <span v-if="cloud.bounds.clipped" class="text-amber-300/90">· 已裁飞点</span>
            </div>
          </div>

          <div v-if="cloud" class="glass rounded-xl px-3 py-2 text-[10px] font-mono animate-fade">
            <div class="grid grid-cols-[46px_1fr] gap-y-1 gap-x-2">
              <span class="text-gray-500">POS</span>
              <span class="text-gray-200 tabular-nums">{{ camPos }}</span>
              <span class="text-gray-500">ROT</span>
              <span class="text-gray-200 tabular-nums">{{ camYawPitch }}</span>
              <span class="text-gray-500">FOV</span>
              <span class="text-gray-200 tabular-nums">{{ camFov }}°</span>
              <span class="text-gray-500">IN VIEW</span>
              <span class="text-cyan-300/90 tabular-nums">{{ inFrustum.toLocaleString() }}</span>
            </div>
          </div>
        </div>

        <!-- 右上工具 -->
        <div class="absolute top-3 right-3 flex items-start gap-1.5">
          <div class="glass rounded-xl overflow-hidden">
            <button
              class="h-8 px-2.5 flex items-center gap-1.5 text-[10px] text-gray-400 hover:text-white transition-colors"
              @click="helpOpen = !helpOpen"
            >
              <svg viewBox="0 0 24 24" class="w-3.5 h-3.5" fill="none">
                <rect x="3" y="6.5" width="18" height="11" rx="2" stroke="currentColor" stroke-width="1.4" />
                <path d="M7 10h.01M10.5 10h.01M14 10h.01M17.5 10h.01M8 13.5h8" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" />
              </svg>
              <span class="hidden lg:block">操作</span>
            </button>
            <div v-if="helpOpen" class="border-t border-white/[0.07] px-3 py-2 space-y-1 text-[10px] text-gray-400 animate-fade">
              <div><kbd class="text-gray-200">拖拽</kbd> 转向</div>
              <div><kbd class="text-gray-200">WASD</kbd> 平移 · <kbd class="text-gray-200">Q/E</kbd> 升降</div>
              <div><kbd class="text-gray-200">滚轮</kbd> 前后 · <kbd class="text-gray-200">Shift</kbd> 加速</div>
            </div>
          </div>
          <button
            class="glass w-8 h-8 grid place-items-center rounded-xl text-gray-400 hover:text-white transition-colors"
            :title="isFullscreen ? '退出全屏' : '全屏'"
            @click="toggleFullscreen"
          >
            <svg viewBox="0 0 24 24" class="w-3.5 h-3.5" fill="none">
              <path
                :d="isFullscreen
                  ? 'M9 4v5H4M15 4v5h5M9 20v-5H4M15 20v-5h5'
                  : 'M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5'"
                stroke="currentColor"
                stroke-width="1.6"
                stroke-linecap="round"
                stroke-linejoin="round"
              />
            </svg>
          </button>
          <button
            class="glass w-8 h-8 grid place-items-center rounded-xl text-gray-400 hover:text-white transition-colors"
            title="回到首个机位"
            @click="resetView"
          >
            <svg viewBox="0 0 24 24" class="w-3.5 h-3.5" fill="none">
              <path d="M4 12a8 8 0 1 0 2.5-5.8M4 4v4.5h4.5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
          </button>
        </div>

        <!-- 空态 -->
        <div
          v-if="!project && !loadingScene"
          class="absolute inset-0 flex items-center justify-center px-8 pointer-events-none"
        >
          <div class="max-w-[520px] text-center pointer-events-auto animate-rise">
            <div class="text-[10px] tracking-[0.34em] uppercase text-cyan-300/50 mb-5">World Model</div>
            <h2 class="text-[30px] leading-[1.25] font-semibold tracking-tight text-white/90">
              一句提示词
              <span class="bg-gradient-to-r from-cyan-200 via-white to-violet-200 bg-clip-text text-transparent">
                走进生成的世界
              </span>
            </h2>
            <p class="mt-3 text-[12px] leading-relaxed text-gray-500">
              先生成多机位视锥，站在任一机位取景；继续补新视角，直到场景闭合，再重建高斯或导出网格。
            </p>
            <div class="mt-7 flex items-center justify-center gap-2 flex-wrap">
              <span class="text-[10px] text-gray-600">免费体验</span>
              <button
                v-for="d in demos.slice(0, 3)"
                :key="d.key"
                class="group flex items-center gap-2 pl-1 pr-2.5 h-9 rounded-xl border border-white/[0.09] bg-white/[0.03] hover:bg-white/[0.07] hover:border-white/20 transition-colors"
                @click="openDemo(d.key)"
              >
                <img
                  v-if="d.preview_url"
                  :src="assetUrl(d.preview_url)"
                  class="w-7 h-7 rounded-lg object-cover"
                  alt=""
                />
                <span class="text-[11px] text-gray-300 group-hover:text-white">{{ d.name }}</span>
              </button>
            </div>
          </div>
        </div>

        <!-- 底部浮层：机位缩略 + 操作 -->
        <div
          v-if="project"
          class="absolute bottom-3 left-1/2 -translate-x-1/2 max-w-[calc(100%-24px)] flex flex-col items-stretch gap-1.5"
        >
          <div
            v-if="enabledViews.length || project.keyframes.length"
            class="w-full rounded-xl glass px-1.5 py-1.5 overflow-x-auto scroll-dark"
          >
            <div class="w-max mx-auto flex items-end gap-1.5">
              <button
                v-for="v in enabledViews"
                :key="v.id"
                class="group relative w-[56px] h-[36px] shrink-0 rounded-lg overflow-hidden border transition-all"
                :class="hoverView === v.id ? 'border-cyan-300/70' : 'border-white/10 hover:border-white/25'"
                @mouseenter="hoverView = v.id"
                @mouseleave="hoverView = ''"
                @click="gotoPose(v.pose)"
              >
                <img v-if="v.image_url" :src="assetUrl(v.image_url)" class="absolute inset-0 w-full h-full object-cover" alt="" loading="lazy" />
                <span v-else class="absolute inset-0 bg-gradient-to-br from-ink-700 to-ink-850 grid place-items-center">
                  <span class="w-1.5 h-1.5 rounded-full" :class="v.kind === 'input' ? 'bg-sky-400' : 'bg-amber-400'" />
                </span>
                <span class="absolute inset-x-0 bottom-0 px-1 py-[1px] text-[8.5px] text-white/80 bg-black/65 truncate">
                  {{ v.label }}
                </span>
              </button>
              <button
                v-for="k in project.keyframes"
                :key="k.id"
                class="w-[56px] h-[36px] shrink-0 rounded-lg border border-dashed border-white/12 grid place-items-center hover:border-cyan-300/40 transition-colors"
                @click="gotoPose(k.pose)"
              >
                <span class="text-[8.5px] text-gray-500 truncate px-1">{{ k.label }}</span>
              </button>
            </div>
          </div>

          <!-- 操作条 -->
          <div
            class="max-w-full glass-strong rounded-[14px] p-1.5 flex items-center gap-1 shadow-glow overflow-x-auto scroll-dark"
          >
          <button
            class="h-8 px-3 rounded-lg bg-white text-gray-900 text-[12px] font-medium hover:bg-gray-100 disabled:opacity-30 disabled:cursor-not-allowed transition-colors flex items-center gap-1.5 shrink-0"
            :disabled="busy || !project.keyframes.length"
            @click="prepareRender"
          >
            生成新视角
            <span class="text-[10px] font-normal text-gray-500 tabular-nums">
              {{ project.keyframes.length }}×{{ price('render') }}
            </span>
          </button>
          <div class="w-px h-5 bg-white/10 mx-1 shrink-0" />
          <button class="tool-btn" :disabled="busy" @click="addOrbit">
            <svg viewBox="0 0 24 24" class="w-3.5 h-3.5" fill="none">
              <ellipse cx="12" cy="12" rx="9" ry="4" stroke="currentColor" stroke-width="1.4" />
              <path d="M12 3v3M18.4 7.5l-2 .8M5.6 7.5l2 .8" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" />
            </svg>
            环绕 ×6
          </button>
          <div class="w-px h-5 bg-white/10 mx-1 shrink-0" />
          <button class="tool-btn" :disabled="busy" @click="prepareSplats('draft')">
            高斯草稿
            <span class="tool-price">{{ price('splats_draft') }}</span>
          </button>
          <button class="tool-btn" :disabled="busy" @click="prepareSplats('refined')">
            精修
            <span class="tool-price">{{ price('splats_refined') }}</span>
          </button>
          <div class="w-px h-5 bg-white/10 mx-1 shrink-0" />
          <button class="tool-btn" :disabled="busy || !!project.mesh_url" @click="prepareMesh">
            {{ project.mesh_url ? 'GLB 已导出' : '导出 GLB' }}
            <span v-if="!project.mesh_url" class="tool-price">{{ price('mesh') }}</span>
          </button>
          <a
            v-if="project.mesh_url"
            :href="assetUrl(project.mesh_url)"
            download
            class="tool-btn"
          >
            <svg viewBox="0 0 24 24" class="w-3.5 h-3.5" fill="none">
              <path d="M12 4v10m0 0 3.5-3.5M12 14 8.5 10.5M5 18h14" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
            </svg>
            下载
          </a>
          <div class="w-px h-5 bg-white/10 mx-1 shrink-0" />
          <button
            class="w-8 h-8 grid place-items-center rounded-lg text-gray-500 hover:text-red-400 hover:bg-red-500/10 transition-colors shrink-0"
            title="删除项目"
            @click="removeProject"
          >
            <svg viewBox="0 0 24 24" class="w-3.5 h-3.5" fill="none">
              <path d="M5 7h14M10 7V5h4v2M8 7l.7 12h6.6L16 7M10.5 10.5v6M13.5 10.5v6" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
          </button>
          </div>
        </div>

        <!-- 加载 -->
        <div
          v-if="loadingScene"
          class="absolute inset-0 z-20 flex flex-col items-center justify-center gap-4 bg-ink-950/72 backdrop-blur-sm"
        >
          <div class="relative w-12 h-12">
            <div class="absolute inset-0 rounded-full border border-white/10" />
            <div class="absolute inset-0 rounded-full border-2 border-transparent border-t-cyan-400 animate-spin" />
            <div class="absolute inset-0 grid place-items-center text-[10px] font-mono text-cyan-300 tabular-nums">
              {{ Math.round(progress * 100) }}
            </div>
          </div>
          <div class="text-[11.5px] text-gray-300">{{ loadingLabel }}</div>
          <div class="w-56 h-[3px] rounded-full bg-white/10 overflow-hidden">
            <div
              class="h-full rounded-full bg-gradient-to-r from-cyan-400 to-emerald-400 transition-[width] duration-200"
              :style="{ width: `${Math.round(progress * 100)}%` }"
            />
          </div>
        </div>
      </main>
    </div>

    <!-- 提示 -->
    <div v-if="error || notice" class="fixed top-[72px] left-1/2 -translate-x-1/2 z-40 max-w-[480px] animate-rise">
      <div class="glass-strong rounded-xl px-3.5 py-2.5 flex items-start gap-2.5 shadow-glow">
        <span
          class="w-1.5 h-1.5 mt-[5px] rounded-full shrink-0"
          :class="error ? 'bg-red-400' : 'bg-emerald-400'"
        />
        <p class="text-[11.5px] leading-relaxed" :class="error ? 'text-red-200' : 'text-emerald-100'">
          {{ error || notice }}
        </p>
        <button
          class="ml-1 w-4 h-4 grid place-items-center rounded text-gray-500 hover:text-white shrink-0"
          @click="error = ''; notice = ''"
        >
          <svg viewBox="0 0 16 16" class="w-3 h-3" fill="none">
            <path d="m4 4 8 8M12 4l-8 8" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" />
          </svg>
        </button>
      </div>
    </div>

    <!-- 费用确认 -->
    <div v-if="pending" class="fixed inset-0 z-50 bg-black/70 backdrop-blur-md flex items-center justify-center p-4">
      <div class="w-full max-w-[420px] rounded-2xl bg-ink-850 border border-white/[0.09] shadow-glow p-6 animate-rise">
        <div class="flex items-start gap-3">
          <span class="w-10 h-10 shrink-0 rounded-xl bg-white/[0.06] grid place-items-center text-cyan-300">
            <svg viewBox="0 0 24 24" class="w-[18px] h-[18px]" fill="none">
              <circle cx="12" cy="12" r="7.5" stroke="currentColor" stroke-width="1.5" />
              <path d="M12 8v8M9.6 10.2h3.3a1.6 1.6 0 0 1 0 3.2H9.6" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
            </svg>
          </span>
          <div class="min-w-0">
            <h3 class="text-[14.5px] font-medium text-white">{{ pending.title }}</h3>
            <p class="mt-1.5 text-[12px] leading-relaxed text-gray-400">{{ pending.detail }}</p>
          </div>
        </div>

        <div class="mt-5 rounded-xl bg-black/35 border border-white/[0.06] px-4 py-3.5 flex items-end justify-between">
          <div>
            <div class="text-[10px] tracking-wide text-gray-500">本次消耗</div>
            <div class="mt-1.5 flex items-baseline gap-1.5">
              <span class="text-[32px] leading-none font-semibold text-white tabular-nums">{{ pending.cost }}</span>
              <span class="text-[10.5px] text-gray-500">积分</span>
            </div>
          </div>
          <div class="text-right">
            <div class="text-[10px] text-gray-500">当前余额</div>
            <div class="mt-1.5 text-[13px] font-mono tabular-nums" :class="pending.cost > credits ? 'text-red-400' : 'text-gray-300'">
              {{ credits }}
            </div>
          </div>
        </div>

        <div class="mt-3 flex items-center justify-between text-[11px]">
          <span class="text-gray-500">支付后余额</span>
          <span class="font-mono tabular-nums" :class="pending.cost > credits ? 'text-red-400' : 'text-gray-300'">
            {{ pending.cost > credits ? '不足' : credits - pending.cost }}
          </span>
        </div>
        <p v-if="pending.cost > credits" class="mt-2 text-[11px] text-red-400">积分不足，请先充值后再试</p>

        <div class="mt-5 flex gap-2">
          <button
            class="flex-1 h-10 rounded-lg border border-white/[0.09] text-[12px] text-gray-400 hover:text-white hover:bg-white/[0.05] transition-colors"
            @click="pending = null"
          >
            取消
          </button>
          <button
            class="flex-1 h-10 rounded-lg bg-white text-gray-900 text-[12px] font-medium hover:bg-gray-100 disabled:opacity-30 transition-colors"
            :disabled="pending.cost > credits || busy"
            @click="runPending"
          >
            确认支付
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, shallowRef } from 'vue'
import { RouterLink } from 'vue-router'
import * as THREE from 'three'
import { assetUrl, worldApi } from '@/api/world'
import { loadScene, type SceneCloud } from '@/lib/pointcloud'
import {
  applyPoseToCamera,
  countInFrustum,
  framingPose,
  frustumCorners,
  frustumEdges,
  orbitPoses,
  poseFromCamera,
  quatFromYawPitch,
  yawPitchFromQuat,
} from '@/lib/pose'
import type {
  WorldDemo,
  WorldPose,
  WorldPricing,
  WorldProject,
  WorldProjectSummary,
  WorldView,
} from '@/types/world'

const projects = ref<WorldProjectSummary[]>([])
const demos = ref<WorldDemo[]>([])
const project = ref<WorldProject | null>(null)
const pricing = ref<WorldPricing | null>(null)
const credits = ref(0)
const prompt = ref('')
const quality = ref<'draft' | 'refined'>('draft')
const busy = ref(false)
const loadingScene = ref(false)
const loadingLabel = ref('正在连接场景…')
const progress = ref(0)
const error = ref('')
const notice = ref('')
const hoverView = ref('')

const leftTab = ref<'demo' | 'project'>('demo')
const helpOpen = ref(false)
const isFullscreen = ref(false)

const canvasEl = ref<HTMLCanvasElement | null>(null)
const viewportEl = ref<HTMLElement | null>(null)

const cloud = shallowRef<SceneCloud | null>(null)

const camPos = ref('0.00, 0.00, 0.00')
const camYawPitch = ref('0°, 0°')
const camFov = ref('58.0')
const inFrustum = ref(0)

const qualityOptions = [
  { value: 'draft' as const, label: '草稿' },
  { value: 'refined' as const, label: '精修' },
]

const leftTabs = [
  { value: 'demo' as const, label: '示例' },
  { value: 'project' as const, label: '项目' },
]

interface Pending {
  title: string
  detail: string
  cost: number
  run: () => Promise<void>
}
const pending = ref<Pending | null>(null)

const enabledCount = computed(() => project.value?.views.filter((v) => v.enabled).length ?? 0)
const enabledViews = computed(() => project.value?.views.filter((v) => v.enabled) ?? [])

function price(key: string): number {
  return pricing.value?.items.find((i) => i.key === key)?.credits ?? 0
}

// ---------------------------------------------------------------- Three.js

let renderer: THREE.WebGLRenderer | null = null
let scene3d: THREE.Scene | null = null
let camera: THREE.PerspectiveCamera | null = null
let cloudObject: THREE.Points | null = null
let helperGroup: THREE.Group | null = null
let frameId = 0
let lastTime = 0
let ro: ResizeObserver | null = null
let readoutAt = 0

const keys = new Set<string>()
let dragging = false
let dragX = 0
let dragY = 0

function initThree() {
  if (!canvasEl.value || !viewportEl.value) return
  // 透明画布：让 CSS 的点阵底纹与光晕透出来，比纯色背景更有空气感
  renderer = new THREE.WebGLRenderer({ canvas: canvasEl.value, antialias: true, alpha: true })
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
  renderer.setClearColor(0x000000, 0)
  scene3d = new THREE.Scene()
  camera = new THREE.PerspectiveCamera(58, 1, 0.05, 200)

  helperGroup = new THREE.Group()
  scene3d.add(helperGroup)

  resize()
  ro = new ResizeObserver(() => resize())
  ro.observe(viewportEl.value)

  canvasEl.value.addEventListener('pointerdown', onPointerDown)
  canvasEl.value.addEventListener('pointermove', onPointerMove)
  canvasEl.value.addEventListener('pointerup', onPointerUp)
  canvasEl.value.addEventListener('pointerleave', onPointerUp)
  canvasEl.value.addEventListener('wheel', onWheel, { passive: false })
  window.addEventListener('keydown', onKeyDown)
  window.addEventListener('keyup', onKeyUp)
  document.addEventListener('fullscreenchange', onFullscreenChange)

  lastTime = performance.now()
  frameId = requestAnimationFrame(loop)
}

function resize() {
  if (!renderer || !camera || !viewportEl.value) return
  const w = viewportEl.value.clientWidth
  const h = viewportEl.value.clientHeight
  if (!w || !h) return
  renderer.setSize(w, h, false)
  camera.aspect = w / h
  camera.updateProjectionMatrix()
}

function loop(t: number) {
  frameId = requestAnimationFrame(loop)
  const dt = Math.min(0.05, (t - lastTime) / 1000)
  lastTime = t
  if (!renderer || !scene3d || !camera) return

  moveCamera(dt)
  renderer.render(scene3d, camera)

  if (t - readoutAt > 120) {
    readoutAt = t
    updateReadout()
  }
}

function moveCamera(dt: number) {
  if (!camera) return
  const speed = (keys.has('shift') ? 3.4 : 1.3) * dt
  const forward = new THREE.Vector3(0, 0, -1).applyQuaternion(camera.quaternion)
  const right = new THREE.Vector3(1, 0, 0).applyQuaternion(camera.quaternion)
  const move = new THREE.Vector3()
  if (keys.has('w')) move.add(forward)
  if (keys.has('s')) move.sub(forward)
  if (keys.has('d')) move.add(right)
  if (keys.has('a')) move.sub(right)
  if (keys.has('e')) move.y += 1
  if (keys.has('q')) move.y -= 1
  if (move.lengthSq() > 0) {
    camera.position.addScaledVector(move.normalize(), speed)
  }
}

function updateReadout() {
  if (!camera) return
  camPos.value = `${camera.position.x.toFixed(2)}, ${camera.position.y.toFixed(2)}, ${camera.position.z.toFixed(2)}`
  const { yaw, pitch } = yawPitchFromQuat([
    camera.quaternion.x,
    camera.quaternion.y,
    camera.quaternion.z,
    camera.quaternion.w,
  ])
  camYawPitch.value = `${((yaw * 180) / Math.PI).toFixed(0)}°, ${((pitch * 180) / Math.PI).toFixed(0)}°`
  camFov.value = camera.fov.toFixed(1)
  if (cloud.value) {
    // 视锥内点数抽样统计：几十万点时全量扫会卡住主线程
    const stride = Math.max(1, Math.ceil(cloud.value.count / 150000))
    inFrustum.value = countInFrustum(cloud.value.positions, poseFromCamera(camera), camera.aspect, stride) * stride
  }
}

function onPointerDown(e: PointerEvent) {
  dragging = true
  dragX = e.clientX
  dragY = e.clientY
  ;(e.target as HTMLElement).setPointerCapture?.(e.pointerId)
}

function onPointerMove(e: PointerEvent) {
  if (!dragging || !camera) return
  const dx = e.clientX - dragX
  const dy = e.clientY - dragY
  dragX = e.clientX
  dragY = e.clientY
  const { yaw, pitch } = yawPitchFromQuat([
    camera.quaternion.x,
    camera.quaternion.y,
    camera.quaternion.z,
    camera.quaternion.w,
  ])
  const nextYaw = yaw - dx * 0.0035
  const nextPitch = Math.max(-1.45, Math.min(1.45, pitch - dy * 0.0035))
  camera.quaternion.set(...quatFromYawPitch(nextYaw, nextPitch))
}

function onPointerUp() {
  dragging = false
}

function onWheel(e: WheelEvent) {
  if (!camera) return
  e.preventDefault()
  const forward = new THREE.Vector3(0, 0, -1).applyQuaternion(camera.quaternion)
  camera.position.addScaledVector(forward, -Math.sign(e.deltaY) * 0.18)
}

function onKeyDown(e: KeyboardEvent) {
  const k = e.key.toLowerCase()
  if (e.key === 'Shift') keys.add('shift')
  else if (['w', 'a', 's', 'd', 'q', 'e'].includes(k)) keys.add(k)
}

function onKeyUp(e: KeyboardEvent) {
  if (e.key === 'Shift') keys.delete('shift')
  else keys.delete(e.key.toLowerCase())
}

function toggleFullscreen() {
  if (document.fullscreenElement) void document.exitFullscreen()
  else void viewportEl.value?.requestFullscreen?.()
}

function onFullscreenChange() {
  isFullscreen.value = !!document.fullscreenElement
}

function resetView() {
  const p = project.value
  if (!camera) return
  const home = p?.views.find((v) => v.enabled) ?? p?.views[0]
  if (home) applyPoseToCamera(camera, home.pose)
  else if (cloud.value) applyPoseToCamera(camera, framingPose(cloud.value.bounds.center, cloud.value.bounds.radius, 58))
}

// ---------------------------------------------------------------- 场景装载

async function openProject(id: number) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    const p = await worldApi.get(id)
    setProject(p)
    await loadCloud(p)
  } catch (e) {
    error.value = msgOf(e)
  } finally {
    busy.value = false
  }
}

function setProject(p: WorldProject) {
  project.value = p
  buildHelpers()
}

async function loadCloud(p: WorldProject) {
  if (!p.scene_url) return
  loadingScene.value = true
  loadingLabel.value = '正在连接场景…'
  progress.value = 0
  try {
    if (cloudObject) cloudObject.visible = false
    const data = await loadScene(
      assetUrl(p.scene_url),
      (r) => {
        progress.value = r
        loadingLabel.value = r >= 1 ? '正在解码点云…' : '正在下载场景点云…'
      },
    )
    cloud.value = data
    attachCloud(data)
    if (camera) {
      // 优先站在场景自己的输入机位上（真实案例就是这样拍的），没有机位才用包围盒取景
      const home = p.views.find((v) => v.enabled) ?? p.views[0]
      applyPoseToCamera(
        camera,
        home ? home.pose : framingPose(data.bounds.center, data.bounds.radius, 58),
      )
    }
    // 对象类示例（单个玩偶 / 蝴蝶）没有自带机位，环绕补四个，后面的流程才走得通
    if (!p.views.length) {
      p.views = orbitPoses(data.bounds.center, data.bounds.radius, 4, 58).map((pose, i) => ({
        id: `v_auto_${i + 1}`,
        label: `环绕 ${i + 1} · 自动`,
        kind: 'input' as const,
        pose,
        image_url: null,
        enabled: true,
        points: 0,
      }))
      buildHelpers()
      if (camera) applyPoseToCamera(camera, p.views[0].pose)
      void persistState()
    }
  } catch (e) {
    error.value = `场景文件不可用（${msgOf(e)}）。可点「高斯重建」按当前视图重算，或改用左侧示例模型。`
  } finally {
    loadingScene.value = false
  }
}

/** 圆形柔边点贴图：默认的方形点会形成明显方格噪点，换成径向渐变后接近 3DGS 的观感。 */
function makeDotTexture(): THREE.Texture {
  const s = 64
  const canvas = document.createElement('canvas')
  canvas.width = s
  canvas.height = s
  const ctx = canvas.getContext('2d')!
  const g = ctx.createRadialGradient(s / 2, s / 2, 0, s / 2, s / 2, s / 2)
  g.addColorStop(0, 'rgba(255,255,255,1)')
  g.addColorStop(0.55, 'rgba(255,255,255,0.92)')
  g.addColorStop(1, 'rgba(255,255,255,0)')
  ctx.fillStyle = g
  ctx.fillRect(0, 0, s, s)
  const tex = new THREE.CanvasTexture(canvas)
  tex.minFilter = THREE.LinearFilter
  return tex
}

let dotTexture: THREE.Texture | null = null

function attachCloud(data: SceneCloud) {
  if (!scene3d) return
  if (cloudObject) {
    scene3d.remove(cloudObject)
    cloudObject.geometry.dispose()
    ;(cloudObject.material as THREE.Material).dispose()
  }
  const geom = new THREE.BufferGeometry()
  geom.setAttribute('position', new THREE.BufferAttribute(data.positions, 3))
  geom.setAttribute('color', new THREE.BufferAttribute(data.colors, 3))
  geom.computeBoundingSphere()
  // 点大小跟随场景尺度，点越密越要小，否则糊成一片色块
  const density = Math.min(1, Math.sqrt(200000 / Math.max(data.count, 1)))
  const size = Math.min(0.032, Math.max(0.0026, data.bounds.radius * 0.0027 * density))
  if (!dotTexture) dotTexture = makeDotTexture()
  const mat = new THREE.PointsMaterial({
    size,
    vertexColors: true,
    sizeAttenuation: true,
    map: dotTexture,
    alphaTest: 0.05,
    transparent: true,
    depthWrite: true,
  })
  cloudObject = new THREE.Points(geom, mat)
  scene3d.add(cloudObject)
}

/** 每个启用视图画一个视锥线框；悬停时加亮。 */
function buildHelpers() {
  if (!helperGroup) return
  for (const child of [...helperGroup.children]) {
    helperGroup.remove(child)
    child.traverse((o) => {
      const line = o as THREE.LineSegments
      line.geometry?.dispose?.()
      ;(line.material as THREE.Material | undefined)?.dispose?.()
    })
  }
  const p = project.value
  if (!p || !camera) return
  const aspect = camera.aspect || 1.6
  const addFrustum = (pose: WorldPose, color: string, opacity: number, far: number) => {
    const corners = frustumCorners(pose, aspect, 0.08, far)
    const geom = new THREE.BufferGeometry()
    geom.setAttribute('position', new THREE.Float32BufferAttribute(frustumEdges(corners), 3))
    const mat = new THREE.LineBasicMaterial({ color, transparent: true, opacity })
    helperGroup!.add(new THREE.LineSegments(geom, mat))
  }
  for (const v of p.views) {
    if (!v.enabled) continue
    const active = hoverView.value === v.id
    addFrustum(v.pose, active ? '#ffffff' : v.kind === 'input' ? '#38bdf8' : '#f59e0b', active ? 0.95 : 0.45, 0.9)
  }
  for (const k of p.keyframes) {
    addFrustum(k.pose, '#a3a3a3', 0.35, 0.9)
  }
}

function gotoPose(pose: WorldPose) {
  if (camera) applyPoseToCamera(camera, pose)
}

// ---------------------------------------------------------------- 付费动作

async function createProject() {
  if (busy.value || prompt.value.trim().length < 2) return
  busy.value = true
  error.value = ''
  notice.value = ''
  try {
    const res = await worldApi.create({ prompt: prompt.value.trim(), quality: quality.value })
    credits.value = res.credits
    setProject(res.project)
    await loadCloud(res.project)
    await refreshProjects()
    notice.value = `场景已生成：${res.project.views.length} 个输入机位，消耗 ${res.project.credits_spent} 积分`
  } catch (e) {
    error.value = msgOf(e)
  } finally {
    busy.value = false
  }
}

async function openDemo(key: string) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  notice.value = ''
  try {
    const res = await worldApi.createDemo(key)
    credits.value = res.credits
    setProject(res.project)
    await loadCloud(res.project)
    await refreshProjects()
    notice.value = `已载入示例场景「${res.project.name}」，不消耗积分`
  } catch (e) {
    error.value = msgOf(e)
  } finally {
    busy.value = false
  }
}

function addKeyframe() {
  const p = project.value
  if (!p || !camera) return
  const pose = poseFromCamera(camera)
  p.keyframes = [
    ...p.keyframes,
    {
      id: `k_${Math.random().toString(36).slice(2, 10)}`,
      label: `机位 ${p.keyframes.length + 1}`,
      pose,
      status: 'pending',
    },
  ]
  buildHelpers()
  void persistState()
}

function addOrbit() {
  const p = project.value
  if (!p || !cloud.value) return
  const poses = orbitPoses(cloud.value.bounds.center, cloud.value.bounds.radius, 6, camera?.fov ?? 58)
  const base = p.keyframes.length
  p.keyframes = [
    ...p.keyframes,
    ...poses.map((pose, i) => ({
      id: `k_${Math.random().toString(36).slice(2, 10)}`,
      label: `环绕 ${base + i + 1}`,
      pose,
      status: 'pending' as const,
    })),
  ]
  buildHelpers()
  void persistState()
  notice.value = '已加入 6 个环绕机位，点「生成新视角」提交'
}

function toggleView(v: WorldView) {
  v.enabled = !v.enabled
  buildHelpers()
  void persistState()
}

async function persistState() {
  const p = project.value
  if (!p) return
  try {
    await worldApi.saveState(p.id, { views: p.views, keyframes: p.keyframes })
  } catch (e) {
    error.value = `状态保存失败：${msgOf(e)}`
  }
}

function prepareRender() {
  const p = project.value
  if (!p) return
  const count = p.keyframes.length
  pending.value = {
    title: '生成新视角',
    detail: `在 ${count} 个待生成机位出图并回传深度。上游接入前后端只记录机位与计费，图像由 Atlas 类服务补齐。`,
    cost: price('render') * count,
    run: async () => {
      const res = await worldApi.render(p.id, p.keyframes.map((k) => k.pose))
      credits.value = res.credits
      setProject({ ...res.project, keyframes: [] })
      await worldApi.saveState(res.project.id, { keyframes: [] })
      notice.value = `已提交 ${res.added_views} 个机位`
    },
  }
}

function prepareSplats(q: 'draft' | 'refined') {
  const p = project.value
  if (!p) return
  pending.value = {
    title: q === 'draft' ? '高斯重建 · 草稿' : '高斯重建 · 精修',
    detail:
      q === 'draft'
        ? '用启用中的视图重建一版可漫游点云，约 3.2 万点。'
        : '更高密度重建，约 9.6 万点，表面更干净，耗时更长。',
    cost: price(q === 'draft' ? 'splats_draft' : 'splats_refined'),
    run: async () => {
      const res = await worldApi.splats(
        p.id,
        q,
        p.views.filter((v) => v.enabled).map((v) => v.id),
      )
      credits.value = res.credits
      setProject(res.project)
      await loadCloud(res.project)
      notice.value = `已重建到 v${res.project.revision}`
    },
  }
}

function prepareMesh() {
  const p = project.value
  if (!p) return
  pending.value = {
    title: '导出网格 GLB',
    detail: '把当前高斯场景转成三角网格，可下载后导入 Blender / Three.js。',
    cost: price('mesh'),
    run: async () => {
      const res = await worldApi.mesh(p.id)
      credits.value = res.credits
      setProject(res.project)
      notice.value = '网格已导出，可点「下载」'
    },
  }
}

async function runPending() {
  if (!pending.value) return
  const action = pending.value
  pending.value = null
  busy.value = true
  error.value = ''
  notice.value = ''
  try {
    await action.run()
  } catch (e) {
    error.value = msgOf(e)
  } finally {
    busy.value = false
  }
}

async function removeProject() {
  const p = project.value
  if (!p) return
  if (!window.confirm(`删除项目「${p.name}」？已消耗积分不退回。`)) return
  busy.value = true
  try {
    await worldApi.remove(p.id)
    project.value = null
    cloud.value = null
    if (cloudObject && scene3d) {
      scene3d.remove(cloudObject)
      cloudObject = null
    }
    buildHelpers()
    await refreshProjects()
    notice.value = '项目已删除'
  } catch (e) {
    error.value = msgOf(e)
  } finally {
    busy.value = false
  }
}

// ---------------------------------------------------------------- 通用

async function refreshProjects() {
  projects.value = await worldApi.list()
}

function msgOf(e: unknown): string {
  if (e && typeof e === 'object' && 'response' in e) {
    const resp = (e as { response?: { data?: { detail?: string } } }).response
    if (resp?.data?.detail) return resp.data.detail
  }
  return e instanceof Error ? e.message : '请求失败'
}

onMounted(async () => {
  initThree()
  try {
    const [p, list, demoList] = await Promise.all([worldApi.pricing(), worldApi.list(), worldApi.demos()])
    pricing.value = p
    credits.value = p.credits
    projects.value = list
    demos.value = demoList
    if (list.length) await openProject(list[0].id)
  } catch (e) {
    error.value = msgOf(e)
  }
})

onBeforeUnmount(() => {
  cancelAnimationFrame(frameId)
  ro?.disconnect()
  window.removeEventListener('keydown', onKeyDown)
  window.removeEventListener('keyup', onKeyUp)
  document.removeEventListener('fullscreenchange', onFullscreenChange)
  cloudObject?.geometry.dispose()
  ;(cloudObject?.material as THREE.Material | undefined)?.dispose()
  dotTexture?.dispose()
  renderer?.dispose()
})
</script>
