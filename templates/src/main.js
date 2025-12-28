import { createApp, ref, reactive, computed, watch, onMounted } from 'vue';
import { useSessions, useFrames, useHighlights, usePorts, useStats, useUtils } from './composables.js';
import { t, initI18n, onI18nChange, getLang, toggleLang } from './i18n.js';

const App = {
    setup() {
        const newSession = reactive({
            name: '',
            comPort: '',
            baudRate: '115200',
            savePath: ''
        });

        const searchText = ref('');
        const filterModule = ref('');
        const selectedColor = ref('#ffeb3b');
        const showHighlightModal = ref(false);
        const selectedFrameForHighlight = ref(null);
        const currentLang = ref(getLang());

        const highlightColors = [
            '#ffeb3b', '#ff9800', '#f44336', '#e91e63',
            '#9c27b0', '#673ab7', '#3f51b5', '#2196f3',
            '#00bcd4', '#009688', '#4caf50', '#8bc34a'
        ];

        const {
            sessions,
            currentSession,
            loading: sessionsLoading,
            loadSessions,
            createSession,
            selectSession,
            startTrace,
            stopTrace,
            deleteSession
        } = useSessions();

        const sessionId = computed(() => currentSession.value?.id);

        const {
            frames,
            loading: framesLoading,
            totalCount,
            loadFrames,
            searchFrames
        } = useFrames(sessionId);

        const {
            highlights,
            loadHighlights,
            addHighlight,
            removeHighlight
        } = useHighlights(sessionId);

        const {
            availablePorts,
            loading: portsLoading,
            loadPorts
        } = usePorts();

        const {
            stats,
            loadStats,
            startAutoRefresh,
            stopAutoRefresh
        } = useStats(sessionId);

        const { formatDate, debounce, showToast } = useUtils();

        const uniqueModules = computed(() => {
            const modules = new Set();
            frames.value.forEach(f => {
                if (f.module !== undefined && f.module !== null) {
                    modules.add(f.module);
                }
            });
            return Array.from(modules).sort((a, b) => a - b);
        });

        const debouncedSearch = debounce((e) => {
            if (searchText.value.trim()) {
                searchFrames(searchText.value);
            } else {
                loadFrames();
            }
        }, 300);

        const refreshPorts = async () => {
            await loadPorts();
            showToast(t('toast.portsRefreshed'), 'success');
        };

        const handleCreateSession = async () => {
            if (!newSession.name.trim()) {
                showToast(t('toast.pleaseEnterName'), 'error');
                return;
            }

            try {
                await createSession({
                    name: newSession.name,
                    com_port: newSession.comPort || 'COM1',
                    baud_rate: parseInt(newSession.baudRate),
                    save_path: newSession.savePath || undefined
                });
                showToast(t('toast.sessionCreated'), 'success');
                newSession.name = '';
                newSession.savePath = '';
            } catch (error) {
                showToast(error.response?.data?.error || 'Failed to create session', 'error');
            }
        };

        const handleStartTrace = async () => {
            if (!currentSession.value) return;

            try {
                await startTrace(currentSession.value.id);
                showToast(t('toast.traceStarted'), 'success');
                startAutoRefresh();
                loadFrames();
            } catch (error) {
                showToast(error.response?.data?.error || t('toast.traceStartFailed'), 'error');
            }
        };

        const handleStopTrace = async () => {
            if (!currentSession.value) return;

            try {
                stopAutoRefresh();
                await stopTrace(currentSession.value.id);
                showToast(t('toast.traceStopped'), 'success');
                loadFrames();
            } catch (error) {
                showToast(error.response?.data?.error || t('toast.traceStopFailed'), 'error');
            }
        };

        const handleDeleteSession = async () => {
            if (!currentSession.value) return;

            const message = t('confirm.deleteSession').replace('{name}', currentSession.value.name);
            if (!confirm(message)) {
                return;
            }

            try {
                await deleteSession(currentSession.value.id);
                showToast(t('toast.sessionDeleted'), 'success');
            } catch (error) {
                showToast(error.response?.data?.error || t('toast.deleteFailed'), 'error');
            }
        };

        const handleExportSession = () => {
            if (!currentSession.value) return;
            const data = JSON.stringify(frames.value, null, 2);
            const blob = new Blob([data], { type: 'application/json' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `${currentSession.value.name}_${new Date().toISOString().slice(0, 10)}.json`;
            a.click();
            URL.revokeObjectURL(url);
            showToast(t('toast.dataExported'), 'success');
        };

        const handleSelectSession = (session) => {
            stopAutoRefresh();
            selectSession(session);
            if (session.status === 'recording') {
                startAutoRefresh();
            }
        };

        const handleApplyColumnHighlight = () => {
            if (!selectedFrameForHighlight.value) {
                showToast(t('toast.selectFrameFirst'), 'error');
                return;
            }

            const column = 'module';
            const existing = highlights.value.find(
                h => h.column_name === column && h.is_column_highlight
            );

            if (existing) {
                removeHighlight(existing.id);
            } else {
                addHighlight(
                    selectedFrameForHighlight.value.id,
                    column,
                    selectedColor.value,
                    true
                );
                showToast(t('toast.columnHighlightApplied'), 'success');
            }
        };

        const handleRowClick = (frame) => {
            selectedFrameForHighlight.value = frame;
        };

        const handleFilterModuleChange = () => {
            loadFrames({ module: filterModule.value || undefined });
        };

        const getFrameClass = (frame) => {
            const classes = [];

            const rowHighlight = highlights.value.find(
                h => h.frame_id === frame.id && !h.is_column_highlight
            );
            if (rowHighlight) {
                classes.push('highlighted');
            }

            return classes.join(' ');
        };

        const getCellClass = (frame, column) => {
            const columnHighlight = highlights.value.find(
                h => h.column_name === column && h.is_column_highlight
            );
            if (columnHighlight && frame[column] === selectedFrameForHighlight.value?.[column]) {
                return 'column-highlight';
            }
            return '';
        };

        const toggleLanguage = () => {
            const newLang = toggleLang();
            currentLang.value = newLang;
        };

        onMounted(async () => {
            initI18n();
            await loadSessions();
            await loadPorts();

            onI18nChange(() => {
                currentLang.value = getLang();
            });
        });

        return {
            newSession,
            searchText,
            filterModule,
            selectedColor,
            showHighlightModal,
            selectedFrameForHighlight,
            highlightColors,
            currentLang,
            sessions,
            currentSession,
            sessionsLoading,
            frames,
            framesLoading,
            totalCount,
            availablePorts,
            portsLoading,
            stats,
            uniqueModules,
            formatDate,
            debouncedSearch,
            refreshPorts,
            toggleLanguage,
            t,
            createSession: handleCreateSession,
            startTrace: handleStartTrace,
            stopTrace: handleStopTrace,
            deleteSession: handleDeleteSession,
            exportSession: handleExportSession,
            selectSession: handleSelectSession,
            applyColumnHighlight: handleApplyColumnHighlight,
            handleRowClick,
            handleFilterModuleChange,
            getFrameClass,
            getCellClass
        };
    },

    template: `
        <header>
            <div class="logo">Serial <span>Trace</span></div>
            <div class="header-actions">
                <button class="btn btn-secondary btn-sm" @click="refreshPorts">{{ t('header.refreshPorts') }}</button>
                <button class="btn btn-language" @click="toggleLanguage">
                    {{ currentLang === 'zh-CN' ? 'EN' : '中文' }}
                </button>
            </div>
        </header>

        <div class="main-content">
            <div class="sidebar">
                <div class="panel">
                    <div class="panel-title">{{ t('sidebar.newSession') }}</div>
                    <div class="form-group">
                        <label>{{ t('form.sessionName') }}</label>
                        <input type="text" class="form-control" v-model="newSession.name" :placeholder="t('form.sessionNamePlaceholder')">
                    </div>
                    <div class="form-group">
                        <label>{{ t('form.port') }}</label>
                        <select class="form-control" v-model="newSession.comPort">
                            <option value="">{{ t('form.selectPort') }}</option>
                            <option v-for="port in availablePorts" :key="port.port" :value="port.port">
                                {{ port.port }} - {{ port.description || t('status.idle') }}
                            </option>
                        </select>
                    </div>
                    <div class="form-group">
                        <label>{{ t('form.baudRate') }}</label>
                        <select class="form-control" v-model="newSession.baudRate">
                            <option value="9600">9600</option>
                            <option value="19200">19200</option>
                            <option value="38400">38400</option>
                            <option value="57600">57600</option>
                            <option value="115200">115200</option>
                            <option value="230400">230400</option>
                            <option value="460800">460800</option>
                            <option value="921600">921600</option>
                        </select>
                    </div>
                    <div class="form-group">
                        <label>{{ t('form.savePath') }}</label>
                        <input type="text" class="form-control" v-model="newSession.savePath" :placeholder="t('form.defaultPath')">
                    </div>
                    <button class="btn btn-primary" style="width: 100%;" @click="createSession" :disabled="!newSession.name">
                        {{ t('form.createSession') }}
                    </button>
                </div>

                <div class="panel">
                    <div class="panel-title">{{ t('sidebar.sessionList') }}</div>
                    <div class="session-list" v-if="sessions.length > 0">
                        <div class="session-item"
                             v-for="session in sessions"
                             :key="session.id"
                             :class="{ active: currentSession && currentSession.id === session.id }"
                             @click="selectSession(session)">
                            <div>
                                <div class="name">{{ session.name }}</div>
                                <div class="meta">{{ formatDate(session.created_at) }} | {{ session.total_frames }} {{ t('table.sequence') }}</div>
                            </div>
                            <span class="status" :class="'status-' + session.status">{{ t('status.' + session.status) }}</span>
                        </div>
                    </div>
                    <div v-else class="empty-state" style="padding: 20px;">
                        <p>{{ t('sidebar.noSessions') }}</p>
                    </div>
                </div>

                <div class="panel" v-if="currentSession">
                    <div class="panel-title">{{ t('sidebar.currentSession') }}</div>
                    <div class="form-group">
                        <label>{{ t('sidebar.sessionName') }}: {{ currentSession.name }}</label>
                    </div>
                    <div class="form-group">
                        <label>{{ t('sidebar.status') }}: <span :class="'status-' + currentSession.status">{{ t('status.' + currentSession.status) }}</span></label>
                    </div>
                    <div class="trace-controls">
                        <button class="btn btn-success"
                                @click="startTrace"
                                :disabled="currentSession.status === 'recording'">
                            {{ t('sidebar.start') }}
                        </button>
                        <button class="btn btn-danger"
                                @click="stopTrace"
                                :disabled="currentSession.status !== 'recording'">
                            {{ t('sidebar.stop') }}
                        </button>
                    </div>
                    <div class="btn-group" style="margin-top: 10px;">
                        <button class="btn btn-secondary btn-sm" @click="exportSession">{{ t('sidebar.export') }}</button>
                        <button class="btn btn-secondary btn-sm" @click="deleteSession">{{ t('sidebar.delete') }}</button>
                    </div>
                </div>

                <div class="panel" v-if="currentSession">
                    <div class="panel-title">{{ t('sidebar.highlightRules') }}</div>
                    <div class="form-group">
                        <label>{{ t('sidebar.selectColor') }}</label>
                        <div class="color-picker">
                            <div class="color-option"
                                 v-for="color in highlightColors"
                                 :key="color"
                                 :style="{ background: color }"
                                 :class="{ selected: selectedColor === color }"
                                 @click="selectedColor = color">
                            </div>
                        </div>
                    </div>
                    <button class="btn btn-primary btn-sm" style="width: 100%; margin-top: 10px;" @click="applyColumnHighlight">
                        {{ t('sidebar.highlightColumn') }}
                    </button>
                    <div class="highlight-list" v-if="highlights.length > 0">
                        <div class="highlight-item" v-for="h in highlights" :key="h.id">
                            <span>{{ h.column_name }} = {{ h.is_column_highlight ? t('highlight.columnHighlight') : t('highlight.rowHighlight') }}</span>
                            <button class="btn btn-danger btn-sm" @click="removeHighlight(h.id)">×</button>
                        </div>
                    </div>
                </div>
            </div>

            <div class="content">
                <div v-if="!currentSession" class="empty-state">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1">
                        <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5"/>
                    </svg>
                    <h3>{{ t('app.title') }}</h3>
                    <p>{{ t('content.welcomeHint') }}</p>
                </div>

                <template v-else>
                    <div class="stats-bar">
                        <div class="stat-item">
                            <div class="stat-value">{{ stats.totalFrames }}</div>
                            <div class="stat-label">{{ t('stats.totalFrames') }}</div>
                        </div>
                        <div class="stat-item">
                            <div class="stat-value">{{ stats.bytesReceived }}</div>
                            <div class="stat-label">{{ t('stats.bytes') }}</div>
                        </div>
                        <div class="stat-item">
                            <div class="stat-value">{{ stats.duration }}</div>
                            <div class="stat-label">{{ t('stats.duration') }}</div>
                        </div>
                        <div class="stat-item">
                            <div class="stat-value">{{ stats.modules }}</div>
                            <div class="stat-label">{{ t('stats.modules') }}</div>
                        </div>
                    </div>

                    <div class="toolbar">
                        <div class="search-box">
                            <input type="text" class="form-control"
                                   v-model="searchText"
                                   @input="debouncedSearch"
                                   :placeholder="t('toolbar.searchPlaceholder')">
                        </div>
                        <select v-model="filterModule" @change="handleFilterModuleChange">
                            <option value="">{{ t('toolbar.allModules') }}</option>
                            <option v-for="m in uniqueModules" :key="m" :value="m">{{ t('toolbar.moduleLabel') }} {{ m }}</option>
                        </select>
                    </div>

                    <div class="data-table-container">
                        <div v-if="framesLoading" class="loading">
                            <div class="spinner"></div>
                            <p>Loading...</p>
                        </div>

                        <table v-else-if="frames.length > 0">
                            <thead>
                                <tr>
                                    <th>{{ t('table.sequence') }}</th>
                                    <th>{{ t('table.timestamp') }}</th>
                                    <th>{{ t('table.module') }}</th>
                                    <th>{{ t('table.srcAddr') }}</th>
                                    <th>{{ t('table.destAddr') }}</th>
                                    <th>{{ t('table.command') }}</th>
                                    <th>{{ t('table.data') }}</th>
                                    <th>{{ t('table.rawData') }}</th>
                                </tr>
                            </thead>
                            <tbody>
                                <tr v-for="frame in frames"
                                    :key="frame.id"
                                    :class="getFrameClass(frame)"
                                    @click="handleRowClick(frame)">
                                    <td>{{ frame.sequence }}</td>
                                    <td>{{ formatDate(frame.timestamp) }}</td>
                                    <td :class="getCellClass(frame, 'module')">{{ frame.module }}</td>
                                    <td :class="getCellClass(frame, 'src_addr')">{{ frame.src_addr }}</td>
                                    <td :class="getCellClass(frame, 'dest_addr')">{{ frame.dest_addr }}</td>
                                    <td :class="getCellClass(frame, 'command')">{{ frame.command }}</td>
                                    <td :class="getCellClass(frame, 'data')">{{ frame.data }}</td>
                                    <td>{{ frame.raw_data }}</td>
                                </tr>
                            </tbody>
                        </table>

                        <div v-else class="empty-state">
                            <p>{{ t('content.noData') }}</p>
                        </div>
                    </div>
                </template>
            </div>
        </div>
    `
};

const app = createApp(App);
app.config.compilerOptions.delimiters = ['{{', '}}'];
console.log('[Vue] App instance created, attempting to mount...');
try {
    app.mount('#app');
    console.log('[Vue] App mounted successfully');
} catch (error) {
    console.error('[Vue] Failed to mount app:', error);
}
