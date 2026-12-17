<template>
  <div class="w-full select-none">
    <!-- Empty state -->
    <div
      v-if="!months || months.length === 0"
      class="h-56 flex flex-col items-center justify-center text-slate-400 dark:text-slate-500 text-xs gap-2"
    >
      <i class="pi pi-chart-bar text-2xl opacity-50"></i>
      <span>Нет данных за выбранный период</span>
    </div>

    <div v-else class="relative">
      <!-- Chart area with Y-axis + Bars -->
      <div class="flex gap-2">
        <!-- Y-axis labels -->
        <div class="w-8 shrink-0 flex flex-col justify-between text-right text-[10px] font-mono text-slate-400 dark:text-slate-500 pb-6 pr-1">
          <span v-for="tick in yTicks" :key="tick">{{ tick }}</span>
        </div>

        <!-- Plot area -->
        <div class="flex-1 min-w-0 relative">
          <!-- Horizontal grid lines -->
          <div class="absolute inset-0 bottom-6 flex flex-col justify-between pointer-events-none">
            <div
              v-for="tick in yTicks"
              :key="`grid_${tick}`"
              class="w-full border-t border-dashed border-slate-200/80 dark:border-slate-800"
            ></div>
          </div>

          <!-- Columns -->
          <div class="relative z-10 h-56 pb-6 flex items-end justify-between gap-1 sm:gap-2">
            <div
              v-for="(m, idx) in months"
              :key="m.key"
              class="flex-1 min-w-0 h-full flex flex-col items-center justify-end relative group"
              @mouseenter="hoveredIndex = idx"
              @mouseleave="hoveredIndex = null"
            >
              <!-- Hover highlight backdrop -->
              <div
                class="absolute inset-x-0 top-0 bottom-0 rounded-md transition-colors pointer-events-none"
                :class="hoveredIndex === idx ? 'bg-slate-100/70 dark:bg-slate-800/50' : ''"
              ></div>

              <!-- Floating Tooltip -->
              <div
                v-if="hoveredIndex === idx"
                class="absolute z-30 bottom-full mb-2 w-48 p-2.5 rounded-lg bg-slate-900 dark:bg-slate-800 text-white text-[11px] shadow-xl border border-slate-700 pointer-events-none"
                :class="tooltipPositionClass(idx)"
              >
                <div class="font-bold text-slate-100 border-b border-slate-700 pb-1 mb-1.5 flex items-center justify-between">
                  <span>{{ m.label }}</span>
                  <span
                    v-if="mode === 'connections'"
                    class="font-mono text-[10px] px-1.5 py-0.2 rounded"
                    :class="m.net_change > 0 ? 'bg-emerald-500/20 text-emerald-300' : (m.net_change < 0 ? 'bg-rose-500/20 text-rose-300' : 'bg-slate-700 text-slate-300')"
                  >
                    {{ m.net_change > 0 ? `+${m.net_change}` : m.net_change }}
                  </span>
                </div>

                <template v-if="mode === 'connections'">
                  <div class="flex items-center justify-between py-0.5">
                    <span class="flex items-center gap-1.5 text-emerald-300">
                      <span class="w-2 h-2 rounded-xs bg-emerald-400"></span>
                      Подключено:
                    </span>
                    <span class="font-mono font-bold">{{ m.connected_total }}</span>
                  </div>
                  <div v-if="isIiko && m.connected_total > 0" class="text-[10px] text-slate-400 pl-3.5 mb-1 font-mono">
                    RMS: {{ m.connected_rms }} • Chain: {{ m.connected_chain }}
                  </div>

                  <div class="flex items-center justify-between py-0.5">
                    <span class="flex items-center gap-1.5 text-rose-300">
                      <span class="w-2 h-2 rounded-xs bg-rose-400"></span>
                      Деактивировано:
                    </span>
                    <span class="font-mono font-bold">{{ m.deactivated_total }}</span>
                  </div>
                  <div v-if="isIiko && m.deactivated_total > 0" class="text-[10px] text-slate-400 pl-3.5 font-mono">
                    RMS: {{ m.deactivated_rms }} • Chain: {{ m.deactivated_chain }}
                  </div>
                </template>

                <template v-else>
                  <div class="flex items-center justify-between py-0.5">
                    <span class="flex items-center gap-1.5 text-indigo-300">
                      <span class="w-2 h-2 rounded-xs bg-indigo-400"></span>
                      Фронты (Fast Food):
                    </span>
                    <span class="font-mono font-bold">{{ m.fronts_count }}</span>
                  </div>
                  <div class="flex items-center justify-between py-0.5 text-slate-300">
                    <span>Запущено заведений:</span>
                    <span class="font-mono">{{ m.connected_total }}</span>
                  </div>
                </template>
              </div>

              <!-- Bars Container -->
              <div class="relative z-10 w-full flex-1 flex items-end justify-center gap-0.5 sm:gap-1 px-0.5">
                <template v-if="mode === 'connections'">
                  <!-- Connected bar -->
                  <div class="flex-1 max-w-[18px] h-full flex flex-col justify-end items-center">
                    <span
                      v-if="m.connected_total > 0"
                      class="text-[9px] font-mono font-bold text-emerald-600 dark:text-emerald-400 leading-none mb-0.5"
                    >
                      {{ m.connected_total }}
                    </span>
                    <div
                      class="w-full rounded-t-sm bg-emerald-500 dark:bg-emerald-500/90 group-hover:bg-emerald-400 transition-all duration-300"
                      :style="{ height: barHeight(m.connected_total) }"
                    ></div>
                  </div>
                  <!-- Deactivated bar -->
                  <div class="flex-1 max-w-[18px] h-full flex flex-col justify-end items-center">
                    <span
                      v-if="m.deactivated_total > 0"
                      class="text-[9px] font-mono font-bold text-rose-500 dark:text-rose-400 leading-none mb-0.5"
                    >
                      {{ m.deactivated_total }}
                    </span>
                    <div
                      class="w-full rounded-t-sm bg-rose-500 dark:bg-rose-500/90 group-hover:bg-rose-400 transition-all duration-300"
                      :style="{ height: barHeight(m.deactivated_total) }"
                    ></div>
                  </div>
                </template>

                <template v-else>
                  <!-- Fronts bar -->
                  <div class="w-full max-w-[26px] h-full flex flex-col justify-end items-center">
                    <span
                      v-if="m.fronts_count > 0"
                      class="text-[9px] font-mono font-bold text-indigo-600 dark:text-indigo-400 leading-none mb-0.5"
                    >
                      {{ m.fronts_count }}
                    </span>
                    <div
                      class="w-full rounded-t-sm bg-gradient-to-t from-indigo-600 to-blue-400 dark:from-indigo-500 dark:to-sky-400 group-hover:brightness-110 transition-all duration-300"
                      :style="{ height: barHeight(m.fronts_count) }"
                    ></div>
                  </div>
                </template>
              </div>

              <!-- X-axis month label -->
              <div
                class="absolute -bottom-6 inset-x-0 text-center text-[10px] font-medium text-slate-500 dark:text-slate-400 truncate px-0.5"
                :title="m.label"
              >
                {{ m.label }}
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Legend -->
      <div class="mt-2 pt-2 border-t border-slate-100 dark:border-slate-800 flex flex-wrap items-center justify-center gap-4 text-[11px] text-slate-600 dark:text-slate-300">
        <template v-if="mode === 'connections'">
          <span class="flex items-center gap-1.5">
            <span class="w-2.5 h-2.5 rounded-xs bg-emerald-500"></span>
            Подключения (по дате запуска)
          </span>
          <span class="flex items-center gap-1.5">
            <span class="w-2.5 h-2.5 rounded-xs bg-rose-500"></span>
            Деактивации (по дате деактивации)
          </span>
        </template>
        <template v-else>
          <span class="flex items-center gap-1.5">
            <span class="w-2.5 h-2.5 rounded-xs bg-indigo-500"></span>
            Фронты RMS (Front Fast Food) по месяцу запуска заведения
          </span>
        </template>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'

const props = defineProps({
  months: {
    type: Array,
    default: () => [],
  },
  mode: {
    type: String,
    default: 'connections', // 'connections' | 'fronts'
  },
  isIiko: {
    type: Boolean,
    default: true,
  },
})

const hoveredIndex = ref(null)

const maxValue = computed(() => {
  let maxVal = 0
  for (const m of props.months || []) {
    if (props.mode === 'connections') {
      maxVal = Math.max(maxVal, m.connected_total || 0, m.deactivated_total || 0)
    } else {
      maxVal = Math.max(maxVal, m.fronts_count || 0)
    }
  }
  if (maxVal <= 4) return 4
  // Round up to a clean multiple of 4 for 4 grid intervals
  const step = Math.ceil(maxVal / 4)
  const niceStep = step <= 5 ? step : Math.ceil(step / 5) * 5
  return niceStep * 4
})

const yTicks = computed(() => {
  const max = maxValue.value
  const step = max / 4
  return [max, Math.round(step * 3), Math.round(step * 2), Math.round(step), 0]
})

const barHeight = (val) => {
  if (!val || val <= 0) return '0%'
  const pct = Math.max((val / maxValue.value) * 100, 3)
  return `${Math.min(pct, 100)}%`
}

const tooltipPositionClass = (idx) => {
  const total = props.months?.length || 1
  if (idx <= 1) return 'left-0'
  if (idx >= total - 2) return 'right-0'
  return 'left-1/2 -translate-x-1/2'
}
</script>
