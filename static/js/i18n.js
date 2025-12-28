const i18n = {
    currentLang: 'zh-CN',

    translations: {
        'zh-CN': {
            app: {
                title: 'Serial Trace',
                subtitle: '串口数据跟踪系统'
            },
            header: {
                refreshPorts: '刷新串口'
            },
            sidebar: {
                newSession: '新建 Trace 会话',
                sessionList: '会话列表',
                noSessions: '暂无会话',
                currentSession: '当前会话控制',
                sessionName: '会话名称',
                status: '状态',
                start: '开始',
                stop: '停止',
                export: '导出',
                delete: '删除',
                highlightRules: '高亮规则',
                selectColor: '选择颜色',
                highlightColumn: '高亮当前列相同值'
            },
            content: {
                welcome: '欢迎使用 Serial Trace',
                welcomeHint: '请从左侧创建一个新的 Trace 会话或选择现有会话',
                noData: '暂无数据'
            },
            stats: {
                totalFrames: '总帧数',
                bytes: '字节数',
                duration: '持续时间(秒)',
                modules: '模块数'
            },
            toolbar: {
                searchPlaceholder: '搜索数据...',
                allModules: '所有模块',
                moduleLabel: '模块'
            },
            table: {
                sequence: '序号',
                timestamp: '时间戳',
                module: '模块',
                srcAddr: '源地址',
                destAddr: '目的地址',
                command: '命令',
                data: '数据',
                rawData: '原始数据'
            },
            form: {
                sessionName: '会话名称',
                sessionNamePlaceholder: '输入会话名称',
                port: '串口',
                selectPort: '选择串口',
                baudRate: '波特率',
                savePath: '数据保存路径',
                defaultPath: '默认路径',
                createSession: '创建会话'
            },
            status: {
                idle: '空闲',
                recording: '录制中',
                stopped: '已停止'
            },
            toast: {
                portsRefreshed: '串口列表已刷新',
                sessionCreated: '会话创建成功',
                pleaseEnterName: '请输入会话名称',
                traceStarted: 'Trace已开始',
                traceStartFailed: '启动Trace失败',
                traceStopped: 'Trace已停止',
                traceStopFailed: '停止Trace失败',
                sessionDeleted: '会话已删除',
                deleteFailed: '删除会话失败',
                dataExported: '数据已导出',
                selectFrameFirst: '请先选择一帧数据',
                columnHighlightApplied: '列高亮已应用'
            },
            confirm: {
                deleteSession: '确定要删除会话 "{name}" 吗？'
            },
            highlight: {
                columnHighlight: '列高亮',
                rowHighlight: '行高亮'
            }
        },
        'en-US': {
            app: {
                title: 'Serial Trace',
                subtitle: 'Serial Data Tracing System'
            },
            header: {
                refreshPorts: 'Refresh Ports'
            },
            sidebar: {
                newSession: 'New Trace Session',
                sessionList: 'Session List',
                noSessions: 'No sessions',
                currentSession: 'Current Session Control',
                sessionName: 'Session Name',
                status: 'Status',
                start: 'Start',
                stop: 'Stop',
                export: 'Export',
                delete: 'Delete',
                highlightRules: 'Highlight Rules',
                selectColor: 'Select Color',
                highlightColumn: 'Highlight Same Column Values'
            },
            content: {
                welcome: 'Welcome to Serial Trace',
                welcomeHint: 'Create a new Trace session or select an existing one from the left',
                noData: 'No data'
            },
            stats: {
                totalFrames: 'Total Frames',
                bytes: 'Bytes',
                duration: 'Duration (s)',
                modules: 'Modules'
            },
            toolbar: {
                searchPlaceholder: 'Search data...',
                allModules: 'All Modules',
                moduleLabel: 'Module'
            },
            table: {
                sequence: '#',
                timestamp: 'Timestamp',
                module: 'Module',
                srcAddr: 'Source',
                destAddr: 'Destination',
                command: 'Command',
                data: 'Data',
                rawData: 'Raw Data'
            },
            form: {
                sessionName: 'Session Name',
                sessionNamePlaceholder: 'Enter session name',
                port: 'Port',
                selectPort: 'Select port',
                baudRate: 'Baud Rate',
                savePath: 'Save Path',
                defaultPath: 'Default path',
                createSession: 'Create Session'
            },
            status: {
                idle: 'Idle',
                recording: 'Recording',
                stopped: 'Stopped'
            },
            toast: {
                portsRefreshed: 'Port list refreshed',
                sessionCreated: 'Session created successfully',
                pleaseEnterName: 'Please enter a session name',
                traceStarted: 'Trace started',
                traceStartFailed: 'Failed to start trace',
                traceStopped: 'Trace stopped',
                traceStopFailed: 'Failed to stop trace',
                sessionDeleted: 'Session deleted',
                deleteFailed: 'Failed to delete session',
                dataExported: 'Data exported',
                selectFrameFirst: 'Please select a frame first',
                columnHighlightApplied: 'Column highlight applied'
            },
            confirm: {
                deleteSession: 'Are you sure you want to delete session "{name}"?'
            },
            highlight: {
                columnHighlight: 'Column Highlight',
                rowHighlight: 'Row Highlight'
            }
        }
    },

    t(key) {
        const keys = key.split('.');
        let result = this.translations[this.currentLang];
        
        for (const k of keys) {
            if (result && result[k] !== undefined) {
                result = result[k];
            } else {
                return key;
            }
        }
        
        return result || key;
    },

    setLang(lang) {
        if (this.translations[lang]) {
            this.currentLang = lang;
            localStorage.setItem('serial_trace_lang', lang);
            document.documentElement.lang = lang;
            this.dispatchChange();
        }
    },

    getLang() {
        return this.currentLang;
    },

    toggle() {
        const newLang = this.currentLang === 'zh-CN' ? 'en-US' : 'zh-CN';
        this.setLang(newLang);
        return newLang;
    },

    init() {
        const savedLang = localStorage.getItem('serial_trace_lang');
        if (savedLang && this.translations[savedLang]) {
            this.setLang(savedLang);
        } else {
            const browserLang = navigator.language || navigator.userLanguage;
            if (browserLang.startsWith('zh')) {
                this.setLang('zh-CN');
            } else {
                this.setLang('en-US');
            }
        }
        return this;
    },

    onChange(callback) {
        document.addEventListener('i18n:change', callback);
    },

    dispatchChange() {
        document.dispatchEvent(new CustomEvent('i18n:change', {
            detail: { lang: this.currentLang }
        }));
    }
};

window.i18n = i18n.init();
