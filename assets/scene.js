/**
 * =====================================================================
 * LÃO SƯ AI - 3D THREE.JS & GSAP CREATIVE ENGINE (MỰC & GIẤY HIỆN ĐẠI)
 * =====================================================================
 * Tác giả: Senior Creative Frontend Engineer
 * Kiến trúc:
 *   - Inject trực tiếp vào window.parent.document từ Streamlit Component
 *   - Quản lý duy nhất 1 WebGL Canvas, không tạo lại khi Streamlit rerun
 *   - Hạt chữ Hán CanvasTexture 3 lớp Parallax + Sóng mực Ink Wave
 *   - Vật thể 3D trung tâm (Lồng đèn ngọc / Icosahedron) phản ứng khi hover 4 thẻ
 *   - GSAP Stagger chữ tiêu đề, 3D tilt thẻ gợi ý, con trỏ chuột mực phát sáng
 *   - Tự động hạ cấu hình (Auto-throttling) khi FPS < 40 & Chế độ tiết kiệm pin
 * =====================================================================
 */

(function () {
    'use strict';

    // -----------------------------------------------------------------
    // 0. CẤU HÌNH TOÀN CỤC (CONFIG - KHÔNG HARDCODE MAGIC NUMBERS)
    // -----------------------------------------------------------------
    const CONFIG = {
        canvasId: 'laosu-three-canvas',
        dotCursorId: 'laosu-cursor-dot',
        ringCursorId: 'laosu-cursor-ring',

        // Số lượng hạt chữ Hán
        particles: {
            normalCount: 180,
            reducedCount: 50,
            hanziList: [
                '你', '好', '学', '爱', '水', '火', '山', '人', '大', '中', '国',
                '道', '心', '书', '师', '龙', '福', '智', '明', '和', '生', '语',
                '文', '华', '墨', '德', '礼', '乐', '美', '天', '诚', '信', '敬',
                '春', '风', '花', '雪', '月', '善', '仁', '义', '博', '雅'
            ],
            colors: ['#1A9C8A', '#F5B83D', '#E5654F', '#1B2A33', '#10665E'],
            zNear: 40,
            zMid: -140,
            zFar: -320
        },

        // Màu sắc giao diện (Theme Mực & Giấy)
        theme: {
            creamBg: 0xF5F0E6,
            tealAccent: 0x1A9C8A,
            tealGlow: 0x2EE6C5,
            goldAccent: 0xF5B83D,
            coralAccent: 0xE5654F,
            inkDark: 0x1B2A33
        },

        // Hiệu năng
        performance: {
            maxPixelRatio: 2,
            fpsThreshold: 40,
            checkFrames: 60
        }
    };

    const win = window.parent || window;
    const doc = win.document;

    // Lấy options truyền từ Streamlit (nếu có)
    const incomingConfig = (typeof window !== 'undefined' && window.__LAOSU_CONFIG__) || (win && win.__LAOSU_CONFIG__) || {};
    const isReducedMotion = incomingConfig.reduceMotion ||
        win.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const hasChatMessages = Boolean(incomingConfig.hasMessages);

    // -----------------------------------------------------------------
    // 1. TẢI THƯ VIỆN QUA CDN PINNED VERSION (THREE@0.160, GSAP@3.12)
    // -----------------------------------------------------------------
    function loadScript(src, id) {
        return new Promise((resolve, reject) => {
            if (doc.getElementById(id)) {
                return resolve();
            }
            const s = doc.createElement('script');
            s.id = id;
            s.src = src;
            s.async = true;
            s.onload = () => resolve();
            s.onerror = (err) => reject(err);
            doc.head.appendChild(s);
        });
    }

    async function ensureLibraries() {
        const tasks = [];
        if (!win.THREE) {
            tasks.push(loadScript('https://cdnjs.cloudflare.com/ajax/libs/three.js/0.160.0/three.min.js', 'three-cdn-script'));
        }
        if (!win.gsap) {
            tasks.push(loadScript('https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js', 'gsap-cdn-script'));
        }
        await Promise.all(tasks);
    }

    // -----------------------------------------------------------------
    // 2. KHỞI TẠO HOẶC CẬP NHẬT ENGINE 3D DUY NHẤT
    // -----------------------------------------------------------------
    ensureLibraries().then(() => {
        if (win.__LAOSU_3D_ENGINE__) {
            // Đã tồn tại -> Chỉ cập nhật trạng thái khi Streamlit Rerun
            win.__LAOSU_3D_ENGINE__.updateState({
                reduceMotion: isReducedMotion,
                hasMessages: hasChatMessages
            });
            return;
        }

        // Khởi tạo lần đầu
        const engine = new Laosu3DEngine(win, doc, CONFIG, {
            reduceMotion: isReducedMotion,
            hasMessages: hasChatMessages
        });
        win.__LAOSU_3D_ENGINE__ = engine;
    }).catch(err => {
        console.warn('[Lão Sư AI] Lỗi nạp thư viện Three.js/GSAP:', err);
    });

    // =================================================================
    // 3. CLASS LAOSU3DENGINE: QUẢN LÝ TOÀN BỘ WEBGL & GSAP
    // =================================================================
    class Laosu3DEngine {
        constructor(windowRef, documentRef, config, state) {
            this.win = windowRef;
            this.doc = documentRef;
            this.cfg = config;
            this.state = state;

            this.width = this.win.innerWidth;
            this.height = this.win.innerHeight;

            this.mouseX = 0;
            this.mouseY = 0;
            this.targetMouseX = 0;
            this.targetMouseY = 0;

            this.burstEnergy = 1.0;
            this.isLowEnd = false;
            this.frameCount = 0;
            this.lastTime = performance.now();

            this.particles = [];
            this.cardHoverIndex = -1;

            this.initCanvas();
            this.initThree();
            this.createHanziTextures();
            this.createHanziParticles();
            this.createInkWaves();
            this.createCentralJewel();
            this.initCustomCursor();
            this.initUIInteractions();
            this.bindEvents();

            this.animate = this.animate.bind(this);
            this.reqId = this.win.requestAnimationFrame(this.animate);
        }

        // -------------------------------------------------------------
        // A. CANVAS & RENDERER SETUP
        // -------------------------------------------------------------
        initCanvas() {
            let canvas = this.doc.getElementById(this.cfg.canvasId);
            if (!canvas) {
                canvas = this.doc.createElement('canvas');
                canvas.id = this.cfg.canvasId;
                this.doc.body.prepend(canvas);
            }
            this.canvas = canvas;
        }

        initThree() {
            const THREE = this.win.THREE;

            this.scene = new THREE.Scene();
            this.scene.fog = new THREE.FogExp2(this.cfg.theme.creamBg, 0.0022);

            this.camera = new THREE.PerspectiveCamera(55, this.width / this.height, 1, 1200);
            this.camera.position.set(0, 0, 180);

            this.renderer = new THREE.WebGLRenderer({
                canvas: this.canvas,
                alpha: true,
                antialias: true,
                powerPreference: 'high-performance'
            });
            this.renderer.setSize(this.width, this.height);
            this.renderer.setPixelRatio(Math.min(this.win.devicePixelRatio || 1, this.cfg.performance.maxPixelRatio));
            this.renderer.setClearColor(this.cfg.theme.creamBg, 1.0);

            // Nhóm đối tượng để tạo hiệu ứng Parallax đa tầng
            this.groupFar = new THREE.Group();
            this.groupMid = new THREE.Group();
            this.groupNear = new THREE.Group();
            this.scene.add(this.groupFar);
            this.scene.add(this.groupMid);
            this.scene.add(this.groupNear);

            // Ánh sáng cho vật thể 3D trung tâm
            const ambientLight = new THREE.AmbientLight(0xffffff, 0.85);
            this.scene.add(ambientLight);

            const pointLight1 = new THREE.PointLight(this.cfg.theme.tealGlow, 2.2, 500);
            pointLight1.position.set(100, 150, 120);
            this.scene.add(pointLight1);
            this.lightTeal = pointLight1;

            const pointLight2 = new THREE.PointLight(this.cfg.theme.goldAccent, 2.0, 500);
            pointLight2.position.set(-120, -100, 100);
            this.scene.add(pointLight2);
            this.lightGold = pointLight2;
        }

        // -------------------------------------------------------------
        // B. TẠO HẠT CHỮ HÁN BẰNG CANVASTEXTURE (CALLIGRAPHY SPRITES)
        // -------------------------------------------------------------
        createHanziTextures() {
            this.hanziTextures = [];
            const fontFamilies = '"Noto Serif SC", "KaiTi", "STKaiti", serif';

            this.cfg.particles.hanziList.forEach(char => {
                this.cfg.particles.colors.forEach(col => {
                    const canvas = this.doc.createElement('canvas');
                    canvas.width = 128;
                    canvas.height = 128;
                    const ctx = canvas.getContext('2d');

                    ctx.clearRect(0, 0, 128, 128);
                    ctx.font = `bold 82px ${fontFamilies}`;
                    ctx.textAlign = 'center';
                    ctx.textBaseline = 'middle';

                    // Đổ bóng nét mực nhẹ
                    ctx.shadowColor = col;
                    ctx.shadowBlur = 6;
                    ctx.fillStyle = col;
                    ctx.fillText(char, 64, 66);

                    const texture = new this.win.THREE.CanvasTexture(canvas);
                    texture.minFilter = this.win.THREE.LinearFilter;
                    this.hanziTextures.push(texture);
                });
            });
        }

        createHanziParticles() {
            const THREE = this.win.THREE;
            const count = this.state.reduceMotion ? this.cfg.particles.reducedCount : this.cfg.particles.normalCount;

            for (let i = 0; i < count; i++) {
                const texture = this.hanziTextures[Math.floor(Math.random() * this.hanziTextures.length)];
                const mat = new THREE.SpriteMaterial({
                    map: texture,
                    transparent: true,
                    opacity: 0.12 + Math.random() * 0.28,
                    depthWrite: false
                });

                const sprite = new THREE.Sprite(mat);

                // Phân bố không gian 3 chiều
                const x = (Math.random() - 0.5) * 580;
                const y = (Math.random() - 0.5) * 380;
                const z = -320 + Math.random() * 380;

                sprite.position.set(x, y, z);

                const baseScale = 14 + Math.random() * 18;
                sprite.scale.set(baseScale, baseScale, 1);

                const pData = {
                    sprite: sprite,
                    baseX: x,
                    baseY: y,
                    baseZ: z,
                    ampX: 6 + Math.random() * 15,
                    ampY: 10 + Math.random() * 22,
                    speedX: 0.3 + Math.random() * 0.5,
                    speedY: 0.4 + Math.random() * 0.6,
                    phase: Math.random() * Math.PI * 2,
                    rotSpeed: (Math.random() - 0.5) * 0.008,
                    rotPhase: Math.random() * Math.PI
                };

                this.particles.push(pData);

                // Gán vào nhóm parallax theo độ sâu
                if (z < -180) {
                    this.groupFar.add(sprite);
                } else if (z < -40) {
                    this.groupMid.add(sprite);
                } else {
                    this.groupNear.add(sprite);
                }
            }
        }

        // -------------------------------------------------------------
        // C. SÓNG MỰC LOANG ĐÁY MÀN HÌNH (INK WAVE NOISE SHADER)
        // -------------------------------------------------------------
        createInkWaves() {
            const THREE = this.win.THREE;
            const geo = new THREE.PlaneGeometry(850, 180, 48, 24);

            // Custom Shader cho sóng mực nước nhẹ nhàng
            const vertexShader = `
                uniform float uTime;
                varying vec2 vUv;
                varying float vElevation;
                void main() {
                    vUv = uv;
                    vec3 pos = position;
                    float wave1 = sin(pos.x * 0.015 + uTime * 0.8) * 8.0;
                    float wave2 = cos(pos.y * 0.03 + uTime * 0.6) * 6.0;
                    float wave3 = sin((pos.x + pos.y) * 0.01 + uTime * 1.1) * 4.0;
                    pos.z += wave1 + wave2 + wave3;
                    vElevation = pos.z;
                    gl_Position = projectionMatrix * modelViewMatrix * vec4(pos, 1.0);
                }
            `;

            const fragmentShader = `
                uniform vec3 uColor;
                uniform float uOpacity;
                varying vec2 vUv;
                varying float vElevation;
                void main() {
                    float fade = smoothstep(1.0, 0.0, vUv.y);
                    float alpha = fade * uOpacity * (0.65 + vElevation * 0.03);
                    gl_FragColor = vec4(uColor, alpha);
                }
            `;

            this.inkUniforms = {
                uTime: { value: 0 },
                uColor: { value: new THREE.Color(this.cfg.theme.tealAccent) },
                uOpacity: { value: 0.16 }
            };

            const mat = new THREE.ShaderMaterial({
                vertexShader,
                fragmentShader,
                uniforms: this.inkUniforms,
                transparent: true,
                depthWrite: false
            });

            this.inkMesh = new THREE.Mesh(geo, mat);
            this.inkMesh.position.set(0, -135, -40);
            this.inkMesh.rotation.x = -Math.PI * 0.35;
            this.scene.add(this.inkMesh);
        }

        // -------------------------------------------------------------
        // D. VẬT THỂ 3D TRUNG TÂM (LỒNG ĐÈN NGỌC / ICOSAHEDRON WIREFRAME)
        // -------------------------------------------------------------
        createCentralJewel() {
            const THREE = this.win.THREE;
            this.jewelGroup = new THREE.Group();

            // 1. Khung dây ngoài phát sáng gradient teal-vàng
            const outerGeo = new THREE.IcosahedronGeometry(36, 1);
            const wireframeMat = new THREE.MeshBasicMaterial({
                color: this.cfg.theme.tealAccent,
                wireframe: true,
                transparent: true,
                opacity: 0.55
            });
            this.outerJewel = new THREE.Mesh(outerGeo, wireframeMat);

            // 2. Lõi ngọc bên trong với hiệu ứng khối ngọc phản quang
            const innerGeo = new THREE.IcosahedronGeometry(27, 0);
            const coreMat = new THREE.MeshStandardMaterial({
                color: 0x2EE6C5,
                emissive: 0x0F3A45,
                roughness: 0.2,
                metalness: 0.7,
                transparent: true,
                opacity: 0.65,
                flatShading: true
            });
            this.innerJewel = new THREE.Mesh(innerGeo, coreMat);

            // 3. Vòng tròn năng lượng bát quái xoay nhẹ
            const ringGeo = new THREE.TorusGeometry(46, 0.8, 16, 64);
            const ringMat = new THREE.MeshBasicMaterial({
                color: this.cfg.theme.goldAccent,
                transparent: true,
                opacity: 0.4
            });
            this.jewelRing = new THREE.Mesh(ringGeo, ringMat);
            this.jewelRing.rotation.x = Math.PI * 0.4;

            this.jewelGroup.add(this.outerJewel);
            this.jewelGroup.add(this.innerJewel);
            this.jewelGroup.add(this.jewelRing);

            this.jewelGroup.position.set(0, 18, -40);
            this.scene.add(this.jewelGroup);

            // Nếu đã có tin nhắn chat thì ẩn nhẹ vật thể trung tâm
            if (this.state.hasMessages) {
                this.jewelGroup.scale.set(0.001, 0.001, 0.001);
                this.jewelGroup.visible = false;
            }
        }

        // -------------------------------------------------------------
        // E. CON TRỎ CHUỘT PHÁT SÁNG THEO CON TRỎ (CUSTOM CURSOR)
        // -------------------------------------------------------------
        initCustomCursor() {
            let dot = this.doc.getElementById(this.cfg.dotCursorId);
            let ring = this.doc.getElementById(this.cfg.ringCursorId);

            if (!dot) {
                dot = this.doc.createElement('div');
                dot.id = this.cfg.dotCursorId;
                this.doc.body.appendChild(dot);
            }
            if (!ring) {
                ring = this.doc.createElement('div');
                ring.id = this.cfg.ringCursorId;
                this.doc.body.appendChild(ring);
            }

            this.cursorDot = dot;
            this.cursorRing = ring;
            this.curX = -100;
            this.curY = -100;
            this.ringX = -100;
            this.ringY = -100;

            const onMouseMove = (e) => {
                this.curX = e.clientX;
                this.curY = e.clientY;
                this.cursorDot.style.left = `${this.curX}px`;
                this.cursorDot.style.top = `${this.curY}px`;
            };

            this.win.addEventListener('mousemove', onMouseMove, { passive: true });
        }

        // -------------------------------------------------------------
        // F. HIỆU ỨNG UI GSAP (STAGGER TIÊU ĐỀ, 3D TILT 4 THẺ, RIPPLE)
        // -------------------------------------------------------------
        initUIInteractions() {
            const gsap = this.win.gsap;
            if (!gsap) return;

            // 1. Phân tách và hiệu ứng Stagger chữ tiêu đề
            const titleEl = this.doc.querySelector('.hero-title');
            if (titleEl && !titleEl.dataset.laosuAnimated) {
                titleEl.dataset.laosuAnimated = 'true';
                const text = titleEl.textContent.trim();
                titleEl.innerHTML = '';

                const chars = text.split('');
                chars.forEach(char => {
                    const span = this.doc.createElement('span');
                    span.className = 'hero-char hero-title-shimmer';
                    span.textContent = char;
                    titleEl.appendChild(span);
                });

                gsap.fromTo(titleEl.querySelectorAll('.hero-char'),
                    { opacity: 0, y: 28, filter: 'blur(8px)' },
                    {
                        opacity: 1,
                        y: 0,
                        filter: 'blur(0px)',
                        duration: 0.9,
                        stagger: 0.04,
                        ease: 'power3.out'
                    }
                );

                const pinyinEl = this.doc.querySelector('.hero-pinyin');
                if (pinyinEl) {
                    gsap.fromTo(pinyinEl,
                        { opacity: 0, y: 15 },
                        { opacity: 1, y: 0, duration: 1.0, delay: 0.6, ease: 'power2.out' }
                    );
                }

                const subEl = this.doc.querySelector('.hero-sub');
                if (subEl) {
                    gsap.fromTo(subEl,
                        { opacity: 0, y: 12 },
                        { opacity: 1, y: 0, duration: 0.9, delay: 0.8, ease: 'power2.out' }
                    );
                }
            }

            // 2. Tương tác 3D Tilt và Spotlight cho 4 thẻ gợi ý
            this.bindCardTiltEffects();

            // 3. Hover vào các phần tử tương tác để phóng to con trỏ chuột
            const interactiveSelectors = 'button, a, input, textarea, [role="button"], .stButton, [data-baseweb="tab"]';
            const bindHoverCursor = () => {
                const elements = this.doc.querySelectorAll(interactiveSelectors);
                elements.forEach(el => {
                    if (el.dataset.laosuCursorBound) return;
                    el.dataset.laosuCursorBound = 'true';
                    el.addEventListener('mouseenter', () => this.doc.body.classList.add('laosu-cursor-hover'));
                    el.addEventListener('mouseleave', () => this.doc.body.classList.remove('laosu-cursor-hover'));
                });
            };
            bindHoverCursor();
            setTimeout(bindHoverCursor, 600);
            setTimeout(bindHoverCursor, 1500);
        }

        bindCardTiltEffects() {
            const gsap = this.win.gsap;
            const cards = this.doc.querySelectorAll('.st-key-quick_cards button');
            if (!cards || cards.length === 0) return;

            cards.forEach((card, idx) => {
                if (card.dataset.laosuTiltBound) return;
                card.dataset.laosuTiltBound = 'true';

                // Tương tác hover: kích hoạt 3D Icosahedron đổi màu & nở nhẹ
                card.addEventListener('mouseenter', () => {
                    this.onCardHover(idx, true);
                });

                card.addEventListener('mouseleave', () => {
                    this.onCardHover(idx, false);
                    if (gsap) {
                        gsap.to(card, {
                            rotateX: 0,
                            rotateY: 0,
                            duration: 0.45,
                            ease: 'power2.out'
                        });
                    }
                });

                card.addEventListener('mousemove', (e) => {
                    const rect = card.getBoundingClientRect();
                    const x = e.clientX - rect.left;
                    const y = e.clientY - rect.top;

                    // Spotlight phản quang theo con trỏ
                    card.style.setProperty('--card-mouse-x', `${(x / rect.width) * 100}%`);
                    card.style.setProperty('--card-mouse-y', `${(y / rect.height) * 100}%`);

                    if (this.state.reduceMotion || !gsap) return;

                    const centerX = rect.width / 2;
                    const centerY = rect.height / 2;
                    const tiltX = ((y - centerY) / centerY) * -7;
                    const tiltY = ((x - centerX) / centerX) * 7;

                    gsap.to(card, {
                        rotateX: tiltX,
                        rotateY: tiltY,
                        transformPerspective: 800,
                        duration: 0.2,
                        ease: 'power1.out'
                    });
                });

                // Click có hiệu ứng năng lượng burst Three.js
                card.addEventListener('click', () => {
                    this.triggerEnergyBurst(2.8);
                });
            });
        }

        onCardHover(cardIndex, isHovering) {
            if (!this.jewelGroup || this.state.hasMessages) return;
            const gsap = this.win.gsap;
            if (!gsap) return;

            if (isHovering) {
                const targetColors = [
                    this.cfg.theme.goldAccent,
                    this.cfg.theme.coralAccent,
                    this.cfg.theme.tealGlow,
                    0x9D4EDD
                ];
                const col = targetColors[cardIndex % targetColors.length];

                gsap.to(this.jewelGroup.scale, { x: 1.25, y: 1.25, z: 1.25, duration: 0.4, ease: 'back.out(1.7)' });
                gsap.to(this.outerJewel.material.color, {
                    r: ((col >> 16) & 255) / 255,
                    g: ((col >> 8) & 255) / 255,
                    b: (col & 255) / 255,
                    duration: 0.35
                });
            } else {
                gsap.to(this.jewelGroup.scale, { x: 1.0, y: 1.0, z: 1.0, duration: 0.5, ease: 'power2.out' });
                const baseCol = this.cfg.theme.tealAccent;
                gsap.to(this.outerJewel.material.color, {
                    r: ((baseCol >> 16) & 255) / 255,
                    g: ((baseCol >> 8) & 255) / 255,
                    b: (baseCol & 255) / 255,
                    duration: 0.4
                });
            }
        }

        triggerEnergyBurst(power = 2.5) {
            this.burstEnergy = power;
            if (this.win.gsap) {
                this.win.gsap.to(this, {
                    burstEnergy: 1.0,
                    duration: 1.2,
                    ease: 'power3.out'
                });
            }
        }

        // -------------------------------------------------------------
        // G. SỰ KIỆN CHUỘT, SCROLL, RESIZE
        // -------------------------------------------------------------
        bindEvents() {
            this.onResize = () => {
                this.width = this.win.innerWidth;
                this.height = this.win.innerHeight;
                this.camera.aspect = this.width / this.height;
                this.camera.updateProjectionMatrix();
                this.renderer.setSize(this.width, this.height);
            };
            this.win.addEventListener('resize', this.onResize, { passive: true });

            this.onMouseMove = (e) => {
                this.targetMouseX = (e.clientX / this.width) * 2 - 1;
                this.targetMouseY = -(e.clientY / this.height) * 2 + 1;
            };
            this.win.addEventListener('mousemove', this.onMouseMove, { passive: true });

            // Hiệu ứng burst tăng tốc hạt khi cuộn chuột
            let scrollTimeout;
            this.onScroll = () => {
                this.burstEnergy = Math.min(this.burstEnergy + 0.35, 2.2);
                clearTimeout(scrollTimeout);
                scrollTimeout = setTimeout(() => {
                    if (this.win.gsap) {
                        this.win.gsap.to(this, { burstEnergy: 1.0, duration: 0.8, ease: 'power2.out' });
                    } else {
                        this.burstEnergy = 1.0;
                    }
                }, 150);
            };
            this.win.addEventListener('scroll', this.onScroll, { passive: true });

            // Bắt sự kiện gửi tin nhắn qua phím Enter hoặc click nút gửi
            const chatInputArea = this.doc.querySelector('[data-testid="stChatInput"]');
            if (chatInputArea) {
                chatInputArea.addEventListener('keydown', (e) => {
                    if (e.key === 'Enter' && !e.shiftKey) {
                        this.triggerEnergyBurst(3.0);
                    }
                });
            }
        }

        // -------------------------------------------------------------
        // H. CẬP NHẬT TRẠNG THÁI TỪ STREAMLIT (RERUN SAFE)
        // -------------------------------------------------------------
        updateState(newState) {
            this.state = Object.assign(this.state, newState);

            if (this.state.reduceMotion) {
                this.doc.body.classList.add('reduce-motion');
            } else {
                this.doc.body.classList.remove('reduce-motion');
            }

            if (this.jewelGroup) {
                const gsap = this.win.gsap;
                if (this.state.hasMessages) {
                    // Đã có tin nhắn: thu nhỏ và ẩn vật thể trung tâm
                    if (gsap) {
                        gsap.to(this.jewelGroup.scale, {
                            x: 0.001, y: 0.001, z: 0.001,
                            duration: 0.6,
                            onComplete: () => { this.jewelGroup.visible = false; }
                        });
                    } else {
                        this.jewelGroup.visible = false;
                    }
                } else {
                    this.jewelGroup.visible = true;
                    if (gsap) {
                        gsap.to(this.jewelGroup.scale, { x: 1.0, y: 1.0, z: 1.0, duration: 0.8, ease: 'back.out(1.5)' });
                    }
                }
            }

            // Gán lại hiệu ứng tilt cho thẻ nếu Streamlit vừa render lại
            setTimeout(() => this.bindCardTiltEffects(), 200);
        }

        // -------------------------------------------------------------
        // I. VÒNG LẶP RENDER CHÍNH (RENDER LOOP)
        // -------------------------------------------------------------
        animate(timeNow) {
            this.reqId = this.win.requestAnimationFrame(this.animate);

            // Kiểm tra FPS tự động hạ tải nếu dưới 40 FPS
            this.frameCount++;
            if (this.frameCount % this.cfg.performance.checkFrames === 0) {
                const deltaSec = (timeNow - this.lastTime) / 1000;
                const fps = this.cfg.performance.checkFrames / deltaSec;
                this.lastTime = timeNow;

                if (fps < this.cfg.performance.fpsThreshold && !this.isLowEnd) {
                    this.isLowEnd = true;
                    this.renderer.setPixelRatio(1);
                    // Ẩn bớt 50% hạt phía xa để giữ mượt mà 60 FPS
                    this.groupFar.visible = false;
                }
            }

            const t = timeNow * 0.001;

            // 1. Lerp con trỏ chuột
            if (this.cursorRing) {
                this.ringX += (this.curX - this.ringX) * 0.16;
                this.ringY += (this.curY - this.ringY) * 0.16;
                this.cursorRing.style.left = `${this.ringX}px`;
                this.cursorRing.style.top = `${this.ringY}px`;
            }

            // 2. Parallax camera theo vị trí chuột
            this.mouseX += (this.targetMouseX - this.mouseX) * 0.05;
            this.mouseY += (this.targetMouseY - this.mouseY) * 0.05;

            if (!this.state.reduceMotion) {
                this.camera.position.x = this.mouseX * 32;
                this.camera.position.y = this.mouseY * 24;
                this.camera.lookAt(0, 0, -100);

                // Parallax 3 lớp độ sâu
                this.groupFar.position.x = -this.mouseX * 18;
                this.groupFar.position.y = -this.mouseY * 14;

                this.groupMid.position.x = -this.mouseX * 30;
                this.groupMid.position.y = -this.mouseY * 22;

                this.groupNear.position.x = -this.mouseX * 45;
                this.groupNear.position.y = -this.mouseY * 34;
            }

            // 3. Chuyển động hạt chữ Hán trôi lơ lửng theo sóng sin
            const speedMultiplier = this.state.reduceMotion ? 0.3 : this.burstEnergy;
            const len = this.particles.length;

            for (let i = 0; i < len; i++) {
                const p = this.particles[i];
                p.sprite.position.x = p.baseX + Math.sin(t * p.speedX * speedMultiplier + p.phase) * p.ampX;
                p.sprite.position.y = p.baseY + Math.cos(t * p.speedY * speedMultiplier + p.phase) * p.ampY;
                p.sprite.material.rotation = Math.sin(t * 0.3 + p.rotPhase) * 0.14;
            }

            // 4. Cập nhật shader sóng mực
            if (this.inkUniforms) {
                this.inkUniforms.uTime.value = t * 0.85;
            }

            // 5. Xoay vật thể 3D trung tâm
            if (this.jewelGroup && this.jewelGroup.visible && !this.state.reduceMotion) {
                this.outerJewel.rotation.x += 0.005 * speedMultiplier;
                this.outerJewel.rotation.y += 0.008 * speedMultiplier;

                this.innerJewel.rotation.x -= 0.007 * speedMultiplier;
                this.innerJewel.rotation.y += 0.006 * speedMultiplier;

                this.jewelRing.rotation.z += 0.012 * speedMultiplier;

                // Nổi nhẹ bồng bềnh
                this.jewelGroup.position.y = 18 + Math.sin(t * 1.5) * 5;
            }

            this.renderer.render(this.scene, this.camera);
        }
    }
})();
