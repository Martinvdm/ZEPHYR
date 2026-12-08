// node_modules/@lit/reactive-element/css-tag.js
var e = globalThis, t = e.ShadowRoot && (e.ShadyCSS === void 0 || e.ShadyCSS.nativeShadow) && "adoptedStyleSheets" in Document.prototype && "replace" in CSSStyleSheet.prototype, n = Symbol(), r = /* @__PURE__ */ new WeakMap(), i = class {
	constructor(e, t, r) {
		if (this._$cssResult$ = !0, r !== n) throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");
		this.cssText = e, this.t = t;
	}
	get styleSheet() {
		let e = this.o, n = this.t;
		if (t && e === void 0) {
			let t = n !== void 0 && n.length === 1;
			t && (e = r.get(n)), e === void 0 && ((this.o = e = new CSSStyleSheet()).replaceSync(this.cssText), t && r.set(n, e));
		}
		return e;
	}
	toString() {
		return this.cssText;
	}
}, a = (e) => new i(typeof e == "string" ? e : e + "", void 0, n), o = (e, ...t) => new i(e.length === 1 ? e[0] : t.reduce((t, n, r) => t + ((e) => {
	if (!0 === e._$cssResult$) return e.cssText;
	if (typeof e == "number") return e;
	throw Error("Value passed to 'css' function must be a 'css' function result: " + e + ". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.");
})(n) + e[r + 1], e[0]), e, n), s = (n, r) => {
	if (t) n.adoptedStyleSheets = r.map((e) => e instanceof CSSStyleSheet ? e : e.styleSheet);
	else for (let t of r) {
		let r = document.createElement("style"), i = e.litNonce;
		i !== void 0 && r.setAttribute("nonce", i), r.textContent = t.cssText, n.appendChild(r);
	}
}, c = t ? (e) => e : (e) => e instanceof CSSStyleSheet ? ((e) => {
	let t = "";
	for (let n of e.cssRules) t += n.cssText;
	return a(t);
})(e) : e, { is: l, defineProperty: u, getOwnPropertyDescriptor: d, getOwnPropertyNames: f, getOwnPropertySymbols: ee, getPrototypeOf: p } = Object, m = globalThis, te = m.trustedTypes, ne = te ? te.emptyScript : "", re = m.reactiveElementPolyfillSupport, h = (e, t) => e, ie = {
	toAttribute(e, t) {
		switch (t) {
			case Boolean:
				e = e ? ne : null;
				break;
			case Object:
			case Array: e = e == null ? e : JSON.stringify(e);
		}
		return e;
	},
	fromAttribute(e, t) {
		let n = e;
		switch (t) {
			case Boolean:
				n = e !== null;
				break;
			case Number:
				n = e === null ? null : Number(e);
				break;
			case Object:
			case Array: try {
				n = JSON.parse(e);
			} catch {
				n = null;
			}
		}
		return n;
	}
}, ae = (e, t) => !l(e, t), oe = {
	attribute: !0,
	type: String,
	converter: ie,
	reflect: !1,
	useDefault: !1,
	hasChanged: ae
};
Symbol.metadata ??= Symbol("metadata"), m.litPropertyMetadata ??= /* @__PURE__ */ new WeakMap();
var g = class extends HTMLElement {
	static addInitializer(e) {
		this._$Ei(), (this.l ??= []).push(e);
	}
	static get observedAttributes() {
		return this.finalize(), this._$Eh && [...this._$Eh.keys()];
	}
	static createProperty(e, t = oe) {
		if (t.state && (t.attribute = !1), this._$Ei(), this.prototype.hasOwnProperty(e) && ((t = Object.create(t)).wrapped = !0), this.elementProperties.set(e, t), !t.noAccessor) {
			let n = Symbol(), r = this.getPropertyDescriptor(e, n, t);
			r !== void 0 && u(this.prototype, e, r);
		}
	}
	static getPropertyDescriptor(e, t, n) {
		let { get: r, set: i } = d(this.prototype, e) ?? {
			get() {
				return this[t];
			},
			set(e) {
				this[t] = e;
			}
		};
		return {
			get: r,
			set(t) {
				let a = r?.call(this);
				i?.call(this, t), this.requestUpdate(e, a, n);
			},
			configurable: !0,
			enumerable: !0
		};
	}
	static getPropertyOptions(e) {
		return this.elementProperties.get(e) ?? oe;
	}
	static _$Ei() {
		if (this.hasOwnProperty(h("elementProperties"))) return;
		let e = p(this);
		e.finalize(), e.l !== void 0 && (this.l = [...e.l]), this.elementProperties = new Map(e.elementProperties);
	}
	static finalize() {
		if (this.hasOwnProperty(h("finalized"))) return;
		if (this.finalized = !0, this._$Ei(), this.hasOwnProperty(h("properties"))) {
			let e = this.properties, t = [...f(e), ...ee(e)];
			for (let n of t) this.createProperty(n, e[n]);
		}
		let e = this[Symbol.metadata];
		if (e !== null) {
			let t = litPropertyMetadata.get(e);
			if (t !== void 0) for (let [e, n] of t) this.elementProperties.set(e, n);
		}
		this._$Eh = /* @__PURE__ */ new Map();
		for (let [e, t] of this.elementProperties) {
			let n = this._$Eu(e, t);
			n !== void 0 && this._$Eh.set(n, e);
		}
		this.elementStyles = this.finalizeStyles(this.styles);
	}
	static finalizeStyles(e) {
		let t = [];
		if (Array.isArray(e)) {
			let n = new Set(e.flat(1 / 0).reverse());
			for (let e of n) t.unshift(c(e));
		} else e !== void 0 && t.push(c(e));
		return t;
	}
	static _$Eu(e, t) {
		let n = t.attribute;
		return !1 === n ? void 0 : typeof n == "string" ? n : typeof e == "string" ? e.toLowerCase() : void 0;
	}
	constructor() {
		super(), this._$Ep = void 0, this.isUpdatePending = !1, this.hasUpdated = !1, this._$Em = null, this._$Ev();
	}
	_$Ev() {
		this._$ES = new Promise((e) => this.enableUpdating = e), this._$AL = /* @__PURE__ */ new Map(), this._$E_(), this.requestUpdate(), this.constructor.l?.forEach((e) => e(this));
	}
	addController(e) {
		(this._$EO ??= /* @__PURE__ */ new Set()).add(e), this.renderRoot !== void 0 && this.isConnected && e.hostConnected?.();
	}
	removeController(e) {
		this._$EO?.delete(e);
	}
	_$E_() {
		let e = /* @__PURE__ */ new Map(), t = this.constructor.elementProperties;
		for (let n of t.keys()) this.hasOwnProperty(n) && (e.set(n, this[n]), delete this[n]);
		e.size > 0 && (this._$Ep = e);
	}
	createRenderRoot() {
		let e = this.shadowRoot ?? this.attachShadow(this.constructor.shadowRootOptions);
		return s(e, this.constructor.elementStyles), e;
	}
	connectedCallback() {
		this.renderRoot ??= this.createRenderRoot(), this.enableUpdating(!0), this._$EO?.forEach((e) => e.hostConnected?.());
	}
	enableUpdating(e) {}
	disconnectedCallback() {
		this._$EO?.forEach((e) => e.hostDisconnected?.());
	}
	attributeChangedCallback(e, t, n) {
		this._$AK(e, n);
	}
	_$ET(e, t) {
		let n = this.constructor.elementProperties.get(e), r = this.constructor._$Eu(e, n);
		if (r !== void 0 && !0 === n.reflect) {
			let i = (n.converter?.toAttribute === void 0 ? ie : n.converter).toAttribute(t, n.type);
			this._$Em = e, i == null ? this.removeAttribute(r) : this.setAttribute(r, i), this._$Em = null;
		}
	}
	_$AK(e, t) {
		let n = this.constructor, r = n._$Eh.get(e);
		if (r !== void 0 && this._$Em !== r) {
			let e = n.getPropertyOptions(r), i = typeof e.converter == "function" ? { fromAttribute: e.converter } : e.converter?.fromAttribute === void 0 ? ie : e.converter;
			this._$Em = r;
			let a = i.fromAttribute(t, e.type);
			this[r] = a ?? this._$Ej?.get(r) ?? a, this._$Em = null;
		}
	}
	requestUpdate(e, t, n, r = !1, i) {
		if (e !== void 0) {
			let a = this.constructor;
			if (!1 === r && (i = this[e]), n ??= a.getPropertyOptions(e), !((n.hasChanged ?? ae)(i, t) || n.useDefault && n.reflect && i === this._$Ej?.get(e) && !this.hasAttribute(a._$Eu(e, n)))) return;
			this.C(e, t, n);
		}
		!1 === this.isUpdatePending && (this._$ES = this._$EP());
	}
	C(e, t, { useDefault: n, reflect: r, wrapped: i }, a) {
		n && !(this._$Ej ??= /* @__PURE__ */ new Map()).has(e) && (this._$Ej.set(e, a ?? t ?? this[e]), !0 !== i || a !== void 0) || (this._$AL.has(e) || (this.hasUpdated || n || (t = void 0), this._$AL.set(e, t)), !0 === r && this._$Em !== e && (this._$Eq ??= /* @__PURE__ */ new Set()).add(e));
	}
	async _$EP() {
		this.isUpdatePending = !0;
		try {
			await this._$ES;
		} catch (e) {
			Promise.reject(e);
		}
		let e = this.scheduleUpdate();
		return e != null && await e, !this.isUpdatePending;
	}
	scheduleUpdate() {
		return this.performUpdate();
	}
	performUpdate() {
		if (!this.isUpdatePending) return;
		if (!this.hasUpdated) {
			if (this.renderRoot ??= this.createRenderRoot(), this._$Ep) {
				for (let [e, t] of this._$Ep) this[e] = t;
				this._$Ep = void 0;
			}
			let e = this.constructor.elementProperties;
			if (e.size > 0) for (let [t, n] of e) {
				let { wrapped: e } = n, r = this[t];
				!0 !== e || this._$AL.has(t) || r === void 0 || this.C(t, void 0, n, r);
			}
		}
		let e = !1, t = this._$AL;
		try {
			e = this.shouldUpdate(t), e ? (this.willUpdate(t), this._$EO?.forEach((e) => e.hostUpdate?.()), this.update(t)) : this._$EM();
		} catch (t) {
			throw e = !1, this._$EM(), t;
		}
		e && this._$AE(t);
	}
	willUpdate(e) {}
	_$AE(e) {
		this._$EO?.forEach((e) => e.hostUpdated?.()), this.hasUpdated || (this.hasUpdated = !0, this.firstUpdated(e)), this.updated(e);
	}
	_$EM() {
		this._$AL = /* @__PURE__ */ new Map(), this.isUpdatePending = !1;
	}
	get updateComplete() {
		return this.getUpdateComplete();
	}
	getUpdateComplete() {
		return this._$ES;
	}
	shouldUpdate(e) {
		return !0;
	}
	update(e) {
		this._$Eq &&= this._$Eq.forEach((e) => this._$ET(e, this[e])), this._$EM();
	}
	updated(e) {}
	firstUpdated(e) {}
};
g.elementStyles = [], g.shadowRootOptions = { mode: "open" }, g[h("elementProperties")] = /* @__PURE__ */ new Map(), g[h("finalized")] = /* @__PURE__ */ new Map(), re?.({ ReactiveElement: g }), (m.reactiveElementVersions ??= []).push("2.1.2");
// node_modules/lit-html/lit-html.js
var se = globalThis, ce = (e) => e, le = se.trustedTypes, ue = le ? le.createPolicy("lit-html", { createHTML: (e) => e }) : void 0, de = "$lit$", _ = `lit$${Math.random().toFixed(9).slice(2)}$`, fe = "?" + _, pe = `<${fe}>`, v = document, y = () => v.createComment(""), b = (e) => e === null || typeof e != "object" && typeof e != "function", me = Array.isArray, he = (e) => me(e) || typeof e?.[Symbol.iterator] == "function", ge = "[ 	\n\f\r]", x = /<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g, _e = /-->/g, ve = />/g, S = RegExp(`>|${ge}(?:([^\\s"'>=/]+)(${ge}*=${ge}*(?:[^ \t\n\f\r"'\`<>=]|("|')|))|$)`, "g"), ye = /'/g, be = /"/g, xe = /^(?:script|style|textarea|title)$/i, Se = (e) => (t, ...n) => ({
	_$litType$: e,
	strings: t,
	values: n
}), C = Se(1), Ce = Se(2), w = Symbol.for("lit-noChange"), T = Symbol.for("lit-nothing"), we = /* @__PURE__ */ new WeakMap(), E = v.createTreeWalker(v, 129);
function Te(e, t) {
	if (!me(e) || !e.hasOwnProperty("raw")) throw Error("invalid template strings array");
	return ue === void 0 ? t : ue.createHTML(t);
}
var Ee = (e, t) => {
	let n = e.length - 1, r = [], i, a = t === 2 ? "<svg>" : t === 3 ? "<math>" : "", o = x;
	for (let t = 0; t < n; t++) {
		let n = e[t], s, c, l = -1, u = 0;
		for (; u < n.length && (o.lastIndex = u, c = o.exec(n), c !== null);) u = o.lastIndex, o === x ? c[1] === "!--" ? o = _e : c[1] === void 0 ? c[2] === void 0 ? c[3] !== void 0 && (o = S) : (xe.test(c[2]) && (i = RegExp("</" + c[2], "g")), o = S) : o = ve : o === S ? c[0] === ">" ? (o = i ?? x, l = -1) : c[1] === void 0 ? l = -2 : (l = o.lastIndex - c[2].length, s = c[1], o = c[3] === void 0 ? S : c[3] === "\"" ? be : ye) : o === be || o === ye ? o = S : o === _e || o === ve ? o = x : (o = S, i = void 0);
		let d = o === S && e[t + 1].startsWith("/>") ? " " : "";
		a += o === x ? n + pe : l >= 0 ? (r.push(s), n.slice(0, l) + de + n.slice(l) + _ + d) : n + _ + (l === -2 ? t : d);
	}
	return [Te(e, a + (e[n] || "<?>") + (t === 2 ? "</svg>" : t === 3 ? "</math>" : "")), r];
}, De = class e {
	constructor({ strings: t, _$litType$: n }, r) {
		let i;
		this.parts = [];
		let a = 0, o = 0, s = t.length - 1, c = this.parts, [l, u] = Ee(t, n);
		if (this.el = e.createElement(l, r), E.currentNode = this.el.content, n === 2 || n === 3) {
			let e = this.el.content.firstChild;
			e.replaceWith(...e.childNodes);
		}
		for (; (i = E.nextNode()) !== null && c.length < s;) {
			if (i.nodeType === 1) {
				if (i.hasAttributes()) for (let e of i.getAttributeNames()) if (e.endsWith(de)) {
					let t = u[o++], n = i.getAttribute(e).split(_), r = /([.?@])?(.*)/.exec(t);
					c.push({
						type: 1,
						index: a,
						name: r[2],
						strings: n,
						ctor: r[1] === "." ? Ae : r[1] === "?" ? je : r[1] === "@" ? Me : O
					}), i.removeAttribute(e);
				} else e.startsWith(_) && (c.push({
					type: 6,
					index: a
				}), i.removeAttribute(e));
				if (xe.test(i.tagName)) {
					let e = i.textContent.split(_), t = e.length - 1;
					if (t > 0) {
						i.textContent = le ? le.emptyScript : "";
						for (let n = 0; n < t; n++) i.append(e[n], y()), E.nextNode(), c.push({
							type: 2,
							index: ++a
						});
						i.append(e[t], y());
					}
				}
			} else if (i.nodeType === 8) {
				if (i.data === fe) c.push({
					type: 2,
					index: a
				});
				else {
					let e = -1;
					for (; (e = i.data.indexOf(_, e + 1)) !== -1;) c.push({
						type: 7,
						index: a
					}), e += _.length - 1;
				}
			}
			a++;
		}
	}
	static createElement(e, t) {
		let n = v.createElement("template");
		return n.innerHTML = e, n;
	}
};
function D(e, t, n = e, r) {
	if (t === w) return t;
	let i = r === void 0 ? n._$Cl : n._$Co?.[r], a = b(t) ? void 0 : t._$litDirective$;
	return i?.constructor !== a && (i?._$AO?.(!1), a === void 0 ? i = void 0 : (i = new a(e), i._$AT(e, n, r)), r === void 0 ? n._$Cl = i : (n._$Co ??= [])[r] = i), i !== void 0 && (t = D(e, i._$AS(e, t.values), i, r)), t;
}
var Oe = class {
	constructor(e, t) {
		this._$AV = [], this._$AN = void 0, this._$AD = e, this._$AM = t;
	}
	get parentNode() {
		return this._$AM.parentNode;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	u(e) {
		let { el: { content: t }, parts: n } = this._$AD, r = (e?.creationScope ?? v).importNode(t, !0);
		E.currentNode = r;
		let i = E.nextNode(), a = 0, o = 0, s = n[0];
		for (; s !== void 0;) {
			if (a === s.index) {
				let t;
				s.type === 2 ? t = new ke(i, i.nextSibling, this, e) : s.type === 1 ? t = new s.ctor(i, s.name, s.strings, this, e) : s.type === 6 && (t = new Ne(i, this, e)), this._$AV.push(t), s = n[++o];
			}
			a !== s?.index && (i = E.nextNode(), a++);
		}
		return E.currentNode = v, r;
	}
	p(e) {
		let t = 0;
		for (let n of this._$AV) n !== void 0 && (n.strings === void 0 ? n._$AI(e[t]) : (n._$AI(e, n, t), t += n.strings.length - 2)), t++;
	}
}, ke = class e {
	get _$AU() {
		return this._$AM?._$AU ?? this._$Cv;
	}
	constructor(e, t, n, r) {
		this.type = 2, this._$AH = T, this._$AN = void 0, this._$AA = e, this._$AB = t, this._$AM = n, this.options = r, this._$Cv = r?.isConnected ?? !0;
	}
	get parentNode() {
		let e = this._$AA.parentNode, t = this._$AM;
		return t !== void 0 && e?.nodeType === 11 && (e = t.parentNode), e;
	}
	get startNode() {
		return this._$AA;
	}
	get endNode() {
		return this._$AB;
	}
	_$AI(e, t = this) {
		e = D(this, e, t), b(e) ? e === T || e == null || e === "" ? (this._$AH !== T && this._$AR(), this._$AH = T) : e !== this._$AH && e !== w && this._(e) : e._$litType$ === void 0 ? e.nodeType === void 0 ? he(e) ? this.k(e) : this._(e) : this.T(e) : this.$(e);
	}
	O(e) {
		return this._$AA.parentNode.insertBefore(e, this._$AB);
	}
	T(e) {
		this._$AH !== e && (this._$AR(), this._$AH = this.O(e));
	}
	_(e) {
		this._$AH !== T && b(this._$AH) ? this._$AA.nextSibling.data = e : this.T(v.createTextNode(e)), this._$AH = e;
	}
	$(e) {
		let { values: t, _$litType$: n } = e, r = typeof n == "number" ? this._$AC(e) : (n.el === void 0 && (n.el = De.createElement(Te(n.h, n.h[0]), this.options)), n);
		if (this._$AH?._$AD === r) this._$AH.p(t);
		else {
			let e = new Oe(r, this), n = e.u(this.options);
			e.p(t), this.T(n), this._$AH = e;
		}
	}
	_$AC(e) {
		let t = we.get(e.strings);
		return t === void 0 && we.set(e.strings, t = new De(e)), t;
	}
	k(t) {
		me(this._$AH) || (this._$AH = [], this._$AR());
		let n = this._$AH, r, i = 0;
		for (let a of t) i === n.length ? n.push(r = new e(this.O(y()), this.O(y()), this, this.options)) : r = n[i], r._$AI(a), i++;
		i < n.length && (this._$AR(r && r._$AB.nextSibling, i), n.length = i);
	}
	_$AR(e = this._$AA.nextSibling, t) {
		for (this._$AP?.(!1, !0, t); e !== this._$AB;) {
			let t = ce(e).nextSibling;
			ce(e).remove(), e = t;
		}
	}
	setConnected(e) {
		this._$AM === void 0 && (this._$Cv = e, this._$AP?.(e));
	}
}, O = class {
	get tagName() {
		return this.element.tagName;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	constructor(e, t, n, r, i) {
		this.type = 1, this._$AH = T, this._$AN = void 0, this.element = e, this.name = t, this._$AM = r, this.options = i, n.length > 2 || n[0] !== "" || n[1] !== "" ? (this._$AH = Array(n.length - 1).fill(/* @__PURE__ */ new String()), this.strings = n) : this._$AH = T;
	}
	_$AI(e, t = this, n, r) {
		let i = this.strings, a = !1;
		if (i === void 0) e = D(this, e, t, 0), a = !b(e) || e !== this._$AH && e !== w, a && (this._$AH = e);
		else {
			let r = e, o, s;
			for (e = i[0], o = 0; o < i.length - 1; o++) s = D(this, r[n + o], t, o), s === w && (s = this._$AH[o]), a ||= !b(s) || s !== this._$AH[o], s === T ? e = T : e !== T && (e += (s ?? "") + i[o + 1]), this._$AH[o] = s;
		}
		a && !r && this.j(e);
	}
	j(e) {
		e === T ? this.element.removeAttribute(this.name) : this.element.setAttribute(this.name, e ?? "");
	}
}, Ae = class extends O {
	constructor() {
		super(...arguments), this.type = 3;
	}
	j(e) {
		this.element[this.name] = e === T ? void 0 : e;
	}
}, je = class extends O {
	constructor() {
		super(...arguments), this.type = 4;
	}
	j(e) {
		this.element.toggleAttribute(this.name, !!e && e !== T);
	}
}, Me = class extends O {
	constructor(e, t, n, r, i) {
		super(e, t, n, r, i), this.type = 5;
	}
	_$AI(e, t = this) {
		if ((e = D(this, e, t, 0) ?? T) === w) return;
		let n = this._$AH, r = e === T && n !== T || e.capture !== n.capture || e.once !== n.once || e.passive !== n.passive, i = e !== T && (n === T || r);
		r && this.element.removeEventListener(this.name, this, n), i && this.element.addEventListener(this.name, this, e), this._$AH = e;
	}
	handleEvent(e) {
		typeof this._$AH == "function" ? this._$AH.call(this.options?.host ?? this.element, e) : this._$AH.handleEvent(e);
	}
}, Ne = class {
	constructor(e, t, n) {
		this.element = e, this.type = 6, this._$AN = void 0, this._$AM = t, this.options = n;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	_$AI(e) {
		D(this, e);
	}
}, Pe = se.litHtmlPolyfillSupport;
Pe?.(De, ke), (se.litHtmlVersions ??= []).push("3.3.3");
var Fe = (e, t, n) => {
	let r = n?.renderBefore ?? t, i = r._$litPart$;
	if (i === void 0) {
		let e = n?.renderBefore ?? null;
		r._$litPart$ = i = new ke(t.insertBefore(y(), e), e, void 0, n ?? {});
	}
	return i._$AI(e), i;
}, Ie = globalThis, k = class extends g {
	constructor() {
		super(...arguments), this.renderOptions = { host: this }, this._$Do = void 0;
	}
	createRenderRoot() {
		let e = super.createRenderRoot();
		return this.renderOptions.renderBefore ??= e.firstChild, e;
	}
	update(e) {
		let t = this.render();
		this.hasUpdated || (this.renderOptions.isConnected = this.isConnected), super.update(e), this._$Do = Fe(t, this.renderRoot, this.renderOptions);
	}
	connectedCallback() {
		super.connectedCallback(), this._$Do?.setConnected(!0);
	}
	disconnectedCallback() {
		super.disconnectedCallback(), this._$Do?.setConnected(!1);
	}
	render() {
		return w;
	}
};
k._$litElement$ = !0, k.finalized = !0, Ie.litElementHydrateSupport?.({ LitElement: k });
var Le = Ie.litElementPolyfillSupport;
Le?.({ LitElement: k }), (Ie.litElementVersions ??= []).push("4.2.2");
// node_modules/@lit/reactive-element/decorators/property.js
var Re = {
	attribute: !0,
	type: String,
	converter: ie,
	reflect: !1,
	hasChanged: ae
}, ze = (e = Re, t, n) => {
	let { kind: r, metadata: i } = n, a = globalThis.litPropertyMetadata.get(i);
	if (a === void 0 && globalThis.litPropertyMetadata.set(i, a = /* @__PURE__ */ new Map()), r === "setter" && ((e = Object.create(e)).wrapped = !0), a.set(n.name, e), r === "accessor") {
		let { name: r } = n;
		return {
			set(n) {
				let i = t.get.call(this);
				t.set.call(this, n), this.requestUpdate(r, i, e, !0, n);
			},
			init(t) {
				return t !== void 0 && this.C(r, void 0, e, t), t;
			}
		};
	}
	if (r === "setter") {
		let { name: r } = n;
		return function(n) {
			let i = this[r];
			t.call(this, n), this.requestUpdate(r, i, e, !0, n);
		};
	}
	throw Error("Unsupported decorator location: " + r);
};
function A(e) {
	return (t, n) => typeof n == "object" ? ze(e, t, n) : ((e, t, n) => {
		let r = t.hasOwnProperty(n);
		return t.constructor.createProperty(n, e), r ? Object.getOwnPropertyDescriptor(t, n) : void 0;
	})(e, t, n);
}
// node_modules/@lit/reactive-element/decorators/state.js
function j(e) {
	return A({
		...e,
		state: !0,
		attribute: !1
	});
}
// src/define.ts
function M(e) {
	return (t) => (customElements.get(e) || customElements.define(e, t), t);
}
// src/i18n.ts
var Be = {
	nl: {
		menu: {
			label: "Hoofdmenu",
			plan: "Plan",
			sets: "Sets",
			battery: "Accu",
			settings: "Instellingen",
			diagnostics: "Diagnose",
			savings: "Besparing",
			stroom: "Stroom"
		},
		header: {
			live: "Actief",
			shadow: "Rekent mee",
			live_title: "ZEPHYR stuurt de accu",
			shadow_title: "Schaduwmodus: ZEPHYR rekent mee maar stuurt niets"
		},
		mode: {
			standby: "Stand-by",
			zero_meter: "Nul op de meter",
			fast_charge: "Snel laden",
			fast_discharge: "Snel ontladen",
			dynamic_forecasting: "Dynamische planning"
		},
		action: {
			standby: "Stand-by",
			charge: "Laden",
			deliver: "Leveren",
			hold: "Vasthouden",
			hold_export: "Vasthouden, zon naar het net",
			export: "Terugleveren",
			blocked: "Geblokkeerd",
			calibration: "Kalibratie"
		},
		now: {
			title: "Nu",
			waiting: "Wacht op de eerste meting…",
			shadow_note: "Zo zou ZEPHYR het doen (schaduwmodus).",
			p1_import: "P1 · afname",
			p1_export: "P1 · teruglevering",
			p1_zero: "P1",
			p1_computed: "Berekend",
			p1_measured: "gemeten",
			p1_computed_hint: "Berekend: wat de meter zou tonen als ZEPHYR stuurde. Gemeten nu: {measured}.",
			curtail_shadow: "Zou nu afknijpen naar {pct} % (schaduwmodus: schrijft niets).",
			p1_measured_both: "gemeten: net {grid}, accu {battery}",
			curtail_title: "Afgeknepen (negatieve terugleverprijs)",
			curtail_sets: "Zendure-set",
			curtail_no_export: "levert niet terug",
			curtail_off: "uit",
			curtail_pct: "op {pct} %"
		},
		battery: {
			title: "Accu",
			of: "{energy} van {capacity}",
			limits: "Grenzen {min}–{max} %",
			buffer: "buffer {value} %",
			sets: "{online} van {total} sets online",
			set: "1 set",
			set_offline: "set offline",
			unknown: "Nog geen gegevens van de set",
			rte: "Rendement {value}",
			rte_title: "Rendement (laden + leveren): geleverd ÷ geladen, met de verandering in SOC verrekend, over de laatste 7 dagen (of minder als het kostenlogboek korter loopt). Zelfde als op het scherm Accu.",
			eta_empty: "Leeg over",
			eta_full: "Vol over",
			eta_hm: "±{h} u {m} min",
			eta_m: "±{m} min",
			eta_days: "±{d} dagen",
			eta_at: "rond {time}",
			eta_title: "Bij het vermogen van nu, tot de ondergrens (met buffer) of de bovengrens. Een schatting: het vermogen verandert met het verbruik en het plan."
		},
		next: {
			title: "Volgende stap",
			in: "over {time}",
			now: "nu",
			hours: "{h} u {m} min",
			minutes: "{m} min",
			at: "{time} · {action}",
			tomorrow: "morgen {time} · {action}",
			charge: "{kwh} uit het net, gemiddeld {price}.",
			deliver: "{kwh} uit de accu; stroom kost dan gemiddeld {price}.",
			export: "{kwh} terugleveren voor gemiddeld {price}.",
			hold: "Accu houdt de lading vast; stroom kost dan gemiddeld {price}.",
			hold_export: "Accu houdt de lading vast en zon gaat naar het net: terugleveren levert nu meer op dan opslaan; stroom kost dan gemiddeld {price}.",
			indicative: "Indicatief: de prijzen van morgen zijn nog niet bekend.",
			none: "Geen wissel meer in het plan.",
			no_price_source: "Kies een prijsbron in de opties om een plan te maken.",
			no_prices: "Geen prijzen sinds {time}; ZEPHYR houdt het net op nul.",
			price_now: "Stroom kost nu {price}"
		},
		status: {
			loading: "ZEPHYR laden…",
			not_loaded: "ZEPHYR is niet geladen. Controleer de integratie onder Instellingen → Apparaten en diensten.",
			disconnected: "Geen verbinding met Home Assistant. De waarden hieronder zijn van {time}.",
			reloading: "ZEPHYR wordt opnieuw geladen…",
			coming: "Dit scherm komt in een volgende versie van het paneel."
		},
		plan: {
			title: "Prijzen en plan",
			title_today: "vandaag",
			title_tomorrow: "morgen",
			title_both: "vandaag en morgen",
			period: "Periode",
			today: "Vandaag",
			tomorrow: "Morgen",
			both: "48 uur",
			now: "Nu · {time}",
			per_kwh: "per kWh, all-in",
			unknown: "nog niet bekend",
			expected_at: "meestal rond 13:00",
			known_at: "bekend sinds {time}",
			sun_day: "zon verwacht {kwh}",
			sun_today: "zon vandaag {kwh}",
			sun_rest: "nog {kwh}",
			stats: "gem. {avg} · laagst {low} · hoogst {high}",
			no_prices: "Geen prijzen voor nu. ZEPHYR houdt het net op nul tot er weer prijzen zijn.",
			reserve: "Bewaarde prijzen: de prijsbron heeft nog geen prijs voor nu.",
			indicative: "De prijzen van morgen zijn nog niet bekend. Het plan voor morgen is indicatief (patroon van vandaag, gestreept).",
			indicative_forecast: "De prijzen van morgen zijn nog niet bekend. Het plan voor morgen rekent met de verwachting van {name} (gestreept).",
			no_quarters: "Geen prijzen voor deze periode.",
			now_short: "nu",
			indicative_short: "indicatief",
			tip_buy: "Inkoop {price}",
			tip_sell: "Teruglevering {price}",
			tip_soc: "SOC na dit kwartier {soc}",
			tip_energy: "Zon {solar} · huis {load}",
			aria: "Prijzen per kwartier; laagst {low} om {low_time}, hoogst {high} om {high_time}. Pijltjestoetsen tonen een kwartier.",
			legend_price: "Prijs per kwartier",
			legend_soc: "SOC verwacht",
			legend_past: "Lichter = voorbij (wat er echt gebeurde)",
			mode_note: "Zo zou het plan zijn. ZEPHYR volgt nu de modus {mode}.",
			shadow_note: "ZEPHYR rekent dit plan mee, maar stuurt de accu niet (schaduwmodus).",
			tip_empty: "Accu leeg: leveren zodra er weer lading is",
			legend_empty: "Accu leeg (niets meer boven minimum en buffer)",
			legend_soc_past: "SOC gemeten",
			actual: "werkelijk",
			no_record: "Niet vastgelegd (HA stond uit)",
			tip_soc_past: "SOC na dit kwartier {soc} (gemeten)",
			tip_energy_past: "Zon {solar} · huis {load}",
			legend_solar: "Zon",
			tip_airco: "Niet uit de accu {kwh}",
			legend_solar_over: "Zon over (accu kan laden)",
			spread: "prijsverschil {value}",
			spread_title: "Hoeveel duurder het duurste kwartier is dan het gemiddelde van de dag. Ruwe maat voor wat leveren op de duurste momenten oplevert, vóór verlies (± 14 %) en slijtage. Bij een gemiddelde rond nul of negatief: het verschil in euro.",
			tip_appliances: "Apparaten: {kwh}",
			runs_label: "Geplande apparaten",
			curtail_mark: "Zonne-overschot wordt afgeknepen",
			tip_curtail: "Terugleverprijs {price}: zonne-overschot {kwh} wordt afgeknepen",
			tip_export_cost: "Teruglevering kost {euro} (geen afknijpen ingesteld)",
			neg_today: "Vandaag {hours} uur negatieve terugleverprijs. Afknijpen staat uit; dat kost naar verwachting {euro}.",
			neg_tomorrow: "Morgen {hours} uur negatieve terugleverprijs. Afknijpen staat uit; dat kost naar verwachting {euro}.",
			neg_both: "Vandaag en morgen {hours} uur negatieve terugleverprijs. Afknijpen staat uit; dat kost naar verwachting {euro}.",
			neg_link: "Instelling aanpassen →",
			legend_negative: "Negatieve terugleverprijs",
			fc_would: "zou nu {action}",
			fc_used: "plan rekent mee",
			fc_source: "bron: {name}",
			fc_action_L: "laden",
			fc_action_H: "vasthouden",
			fc_action_H0: "vasthouden, zon naar het net",
			fc_action_N: "leveren",
			fc_action_X: "terugleveren",
			fc_label: "Verwacht",
			fc_stats: "gem. {avg} · laagst {lowat} · hoogst {at}",
			fc_info: "alleen ter info",
			legend_price_bands: "Prijs: goedkoop · normaal · duur",
			fc_info_label: "Wat de verwachting in de grafiek betekent",
			fc_info_bar_low: "Staaf: de prijs waarmee de planner rekent, de lage kant van de verwachting.",
			fc_info_bar_mid: "Staaf: de prijs waarmee de planner rekent, de middelste verwachting.",
			fc_info_line: "Stippellijn: de middelste verwachting.",
			fc_info_band: "Vlak: de band van laag tot hoog. Ongeveer 8 van de 10 prijzen vallen erbinnen.",
			fc_info_careful: "De planner rekent voorzichtig met de lage kant van de verwachting.",
			fc_old: "Verwachting van {when}: {h} uur oud bij het eerste verwachte kwartier.",
			fc_anchor: "Bijgesteld met {d} op de laatste echte prijzen, aflopend over 24 uur."
		},
		blocks: {
			title: "Blokken",
			none: "Geen blokken in het plan.",
			tomorrow: "morgen",
			charge: "{kwh} · gem. {price}",
			deliver: "{kwh} · stroom gem. {price}",
			hold: "stroom gem. {price}",
			hold_export: "zon naar het net · stroom gem. {price}",
			export: "{kwh} · gem. {price}",
			what_charge: "Laden uit het net",
			what_deliver: "Leveren aan het huis",
			what_hold: "Vasthouden",
			what_export: "Overschot terugleveren",
			indicative: "indicatief",
			title_today: "Blokken vandaag",
			title_tomorrow: "Blokken morgen",
			title_both: "Blokken, 48 uur",
			none_tomorrow: "Nog geen blokken voor morgen.",
			solar: "laadt ± {kwh} met zon",
			what_hold_export: "Vasthouden"
		},
		why: {
			title: "Waarom dit plan",
			cheapest: "Goedkoopst laden: {time} (gemiddeld {price}).",
			peak: "Duurste moment: {time} ({price}). Daar levert de accu het meeste op.",
			no_charge: "Laden uit het net is in deze periode niet goedkoper dan wachten; de accu gebruikt wat er is.",
			indicative: "Morgen is nog indicatief; de prijzen komen meestal rond 13:00 en dan rekent het plan opnieuw.",
			title_today: "Waarom dit plan, vandaag",
			title_tomorrow: "Waarom dit plan, morgen",
			title_both: "Waarom dit plan",
			solar: "Zon laadt de accu {day}tussen {from} en {to} (± {kwh}).",
			b: {
				cost: "Een kWh kost in de accu dan {cost} (verlies en slijtage meegerekend).",
				later: "Later vervangt hij stroom van gemiddeld {later}.",
				later_gain: "Later vervangt hij stroom van gemiddeld {later}: scheelt ± {gain}.",
				limit_full: "Om {time} is de accu vol ({soc}).",
				limit_enough: "Tot {soc}: meer laden levert later niets extra op.",
				earlier_dearer: "Eerder laden is duurder: vóór {time} {price}.",
				charge_solar: "Zonne-overschot gaat de accu in.",
				hold_for_later: "De lading is straks meer waard: vanaf {from} gemiddeld {later}.",
				hold_for_later_peak: "De lading is straks meer waard: vanaf {from} gemiddeld {later}, piek {peak} om {at}.",
				hold_wait_cheaper: "De accu is leeg; laden wacht op {time}, dan {price}.",
				hold_empty: "De accu is leeg en laden uit het net loont nu niet.",
				buffer: "De planner houdt {buffer} buffer achter voor onverwacht verbruik (instelling Buffer). Valt het verbruik hoger uit, dan levert de accu door tot {min}.",
				hold_full: "De accu is vol; leveren loont nu niet.",
				hold_no_gain: "Leveren levert nu niet meer op dan vasthouden: de prijs wordt later niet hoger.",
				hold_calibration: "Kalibratie: de accu blijft vol tot de set klaar is.",
				hold_export: "Zon gaat naar het net voor {price} per kWh; de accu houdt zijn lading vast.",
				deliver: "De stroom kost dan meer dan de {cost} die de lading kostte.",
				deliver_start: "De stroom kost dan gemiddeld {later}; de accu levert wat er al in zat.",
				export: "Terugleveren levert {price} per kWh, meer dan bijladen later kost ({later}).",
				export_plain: "Terugleveren levert {price} per kWh.",
				empty_from: "Vanaf {time} leeg",
				avg: "gem. {price}",
				no_grid_charge_title: "Geen laden uit het net",
				no_grid_charge: "Het grootste prijsverschil is te klein na verlies en slijtage.",
				saving_today: "Verwacht rest van vandaag: {cost} stroomkosten, zonder accu {without} · besparing ± {saving}",
				saving_day: "Verwacht {day}: {cost} stroomkosten, zonder accu {without} · besparing ± {saving}",
				buffer_used_title: "Buffer gebruikt vanaf {time}",
				buffer_used: "De accu levert {kwh} uit de buffer ({buffer}): om {time} laadt hij goedkoper bij.",
				buffer_used_no_refill: "De accu levert {kwh} uit de buffer ({buffer}): later laadt hij goedkoper bij.",
				limit_solar: "Niet verder: overdag vult de zon de accu (± {kwh}).",
				sun_today: "Zon vandaag ± {kwh}",
				sun_day: "Zon {day} ± {kwh}",
				sun_to_battery: "{kwh} de accu in",
				sun_to_house: "{kwh} direct naar het huis",
				sun_to_grid: "{kwh} naar het net",
				sun_no_battery: "{parts}; niets over voor de accu.",
				room_solar: "Ruimte maken voor de zon: vanaf {time} zou de accu vol zijn en past {kwh} zon niet meer (die gaat dan het net op tegen {price}).",
				room_export_solar: "Nu terugleveren levert {now} op, later zou dezelfde zon {then} opbrengen.",
				room_gain: "Scheelt ± {gain}.",
				room_negative: "Ruimte maken voor negatieve prijzen: {from}–{to} kost laden geld terug (laagste {price}), en dan is er {kwh} ruimte nodig.",
				room_negative_short: "Ruimte maken voor negatieve prijzen ({from}–{to}, laagste {price}).",
				room_foot_solar: "Het plan maakt vóór {time} {kwh} ruimte voor de zon.",
				room_foot_negative: "Het plan maakt vóór {time} {kwh} ruimte voor negatieve prijzen."
			}
		},
		sets: {
			none: "Nog geen set gevonden.",
			summary: "Samenvatting",
			batteries: "Accu's",
			all_online: "{n} · alle online",
			some_offline: "{n} · niet alle online",
			soc_spread: "SOC-spreiding",
			cell_spread_today: "Celspreiding vandaag",
			set: "Set {n}",
			packs_n: "{n} accu's",
			power: "Vermogen",
			solar: "Zon",
			inverter: "Omvormer",
			last_full: "Laatst 100 %",
			today: "vandaag",
			unknown: "onbekend",
			switches: "Schakelingen",
			switches_n: "{n} in 24 u",
			switches_tip: "waarvan door ZEPHYR gevraagd: {n}",
			limits: "Grenzen in de set",
			add: "+ Set toevoegen",
			max_sets: "Maximaal 6 sets",
			in_set: "Accu's in de set",
			pack_power_note: "Vermogen aan de accukant · − = leveren",
			built_in: "Ingebouwd",
			pack: "Accu {n}",
			unknown_type: "type onbekend",
			temp: "Temperatuur",
			cells: "Cellen",
			cell_delta: "Celverschil",
			cell: {
				good: "Goed",
				balancing: "Balanceert",
				imbalance: "Onbalans",
				null: "–"
			},
			cell_note: "Celverschil = hoogste min laagste celspanning in de accu (de set meldt per 10 mV). In het midden van de lading zegt het weinig: de spanning van LiFePO4 is daar vlak. Het wordt beoordeeld als de accu (bijna) vol is en met weinig stroom laadt (hooguit 0,1 C): tot 30 mV Goed, tot 100 mV Balanceert (normaal bovenin; de set werkt het weg), daarboven Onbalans.",
			activity_title: "Wat deed de set · afgelopen 24 uur",
			no_activity: "Nog geen kwartieren in het kostenlogboek.",
			status: {
				offline: "Offline",
				fault: "Storing",
				calibrating: "Kalibreert",
				bypass: "Bypass",
				standby: "Stand-by",
				charging: "Laden",
				discharging: "Leveren",
				full: "Vol",
				empty: "Leeg"
			},
			not_judged: "bij vol beoordeeld",
			not_judged_title: "Het celverschil wordt beoordeeld als de accu (bijna) vol is en met weinig stroom laadt.",
			days_title: "Wat deed de accu per dag · afgelopen 7 dagen",
			days_solar: "laden uit zon",
			days_grid: "laden uit net",
			days_house: "leveren aan huis",
			days_export: "leveren aan net",
			days_note: "kWh aan de accukant van de omvormer (AC) · vandaag tot nu",
			days_up: "geladen ↑",
			days_down: "geleverd ↓",
			days_charged: "Geladen",
			days_charged_sub: "zon + net",
			days_delivered: "Geleverd",
			days_delivered_sub: "huis + net",
			days_cycles: "Cycli",
			days_soc: "SOC",
			days_soc_sub: "laagste – hoogste",
			days_week: "Week",
			days_week_charged: "geladen {kwh} kWh (zon {solar} · net {grid})",
			days_week_delivered: "geleverd {kwh} kWh",
			days_week_cycles: "{n} cycli",
			days_week_efficiency: "rendement {pct}",
			days_week_price: "uit net gem. {price}/kWh",
			days_explain: "Cycli = geleverd ÷ bruikbare capaciteit ({usable} kWh tussen de grenzen). Rendement = geleverd ÷ geladen over de week, met de verandering in SOC verrekend. Uit het kostenlogboek, per afgesloten kwartier.",
			days_n: "{n} dagen",
			edit_aria: "{name} bewerken",
			phase_unknown: "fase ?",
			phases: "Fasen",
			phase_unknown_note: "Fase onbekend: ZEPHYR rekent dan met het slechtste geval.",
			edit_title: "{name} bewerken",
			close: "Sluiten",
			name: "Naam",
			phase: "Fase",
			phase_dont_know: "Weet ik niet",
			recognise: "Herkennen",
			model: "Model",
			serial: "Serienummer",
			copy: "kopieer",
			copied: "gekopieerd",
			ip: "IP-adres",
			power_now: "Vermogen nu",
			live: "live",
			recognise_help: "Het serienummer staat op het typeplaatje van de omvormer en in de Zendure-app. Herkennen: zet een apparaat aan en kijk welke set het vermogen ziet veranderen. De fase is nodig om bij netladen de hoofdzekering te bewaken.",
			cancel: "Annuleren",
			save: "Opslaan",
			packs_1: "1 accu",
			max_charge: "Laden max. {w}",
			max_deliver: "Leveren max. {w}",
			model_max: "(model: {w})",
			limits_more: "Meer over het maximale vermogen",
			limits_lower: "De set meldt zelf {w}. Dat is waarschijnlijk ingesteld in de Zendure-app of door een ander systeem. ZEPHYR houdt zich aan wat de set meldt.",
			blocked_charge: "Laden geblokkeerd (0 W): de set meldt max. laden 0 W.",
			blocked_deliver: "Leveren geblokkeerd (0 W): de set meldt max. leveren 0 W.",
			limit_changed_charge: "laden gewijzigd om {time} (was {w})",
			limit_changed_deliver: "leveren gewijzigd om {time} (was {w})",
			together: "Samen",
			asked: "gevraagd {w}",
			asked_label: "Gevraagd",
			dist_active: "actief",
			dist_rest: "rust",
			dist_blocked: "Start mislukt, even overgeslagen ({min} min).",
			start_time: "Starttijd",
			start_time_v: "koud {cold} s, wakker {awake} s",
			og: {
				title: "Off-grid-stopcontact",
				on: "Aan",
				off: "Uit",
				eco: "Economisch",
				power_now: "{w} nu",
				off_now: "Staat uit",
				waiting: "Wacht op de set…",
				failed: "De set nam het niet over en staat nog {state}. Probeer het opnieuw of kijk in de Zendure-app.",
				shadow: "Schaduwmodus: ZEPHYR zet het stopcontact niet om.",
				awake: "Levert stroom: de set gaat niet in stand-by."
			},
			sf: {
				now_deliver: "Levert {w} kW van {limit} kW, sinds {since}",
				now_charge: "Laadt {w} kW van {limit} kW, sinds {since}",
				cause_heat: "Waarschijnlijk te warm: {temps}.",
				cause_low_soc: "Accu bijna leeg; de set beperkt zelf.",
				cause_unknown: "De set geeft geen reden.",
				inv: "omvormer {c} °C",
				pack: "accu {c} °C",
				holds: "ZEPHYR vraagt niet meer dan de set haalt.",
				past_1: "Afgelopen 24 u één keer minder dan gevraagd:",
				past_n: "Afgelopen 24 u {n} keer minder dan gevraagd, laatst:",
				last: "{from}–{until}, gem. {mean} van {limit} kW ({cause}).",
				short_heat: "warmte",
				short_low_soc: "bijna leeg",
				short_unknown: "reden onbekend",
				holds_heat: "ZEPHYR vraagt niet meer dan de set haalt en gaat weer omhoog als hij afkoelt.",
				cause_stuck: "De set lijkt vast te zitten: het vermogen beweegt niet mee met de opdracht. Herstart de set: uit met de knop (6 s), 3 minuten wachten, weer aan.",
				short_stuck: "lijkt vast"
			},
			cycles_before: "Cycli vóór ZEPHYR",
			cycles_before_help: "ZEPHYR telt vanaf de installatie. Vul hier in wat de set al had (bijv. uit de Zendure-app), als je het totaal wilt zien. Een andere integratie kan cycli anders tellen; kleine verschillen zijn normaal. Leeg = 0.",
			cycles_before_bad: "Vul een getal in tussen 0 en 100.000.",
			cal_short: "Kalibreert · leveren wacht tot uiterlijk {until}",
			cal_latest: "leveren uiterlijk weer om {until}",
			cal_what: "De set stelt zijn SOC bij en levert intussen niet; laden mag wel. Daarna levert ZEPHYR weer volgens het plan.",
			calibrating_packs: "Tijdens het kalibreren kan een accu stilstaan of een andere SOC tonen; dat hoort erbij.",
			cal_stat: "Kalibratie",
			cal_stat_v: "bezig · tot uiterlijk {until}",
			calibrating_since: "Kalibreert sinds {since}",
			calibrating_note: "De set stelt zijn SOC bij. Leveren wacht tot hij klaar is, uiterlijk tot {until}; laden mag wel.",
			pack_idle: "Doet niet mee",
			pack_idle_deliver: "De set levert, maar deze accu staat in rust (0 W). Blijft dat zo terwijl de set minder levert dan gevraagd, herstart de set dan.",
			pack_idle_charge: "De set laadt, maar deze accu staat in rust (0 W).",
			pref_first: "eerst",
			pref_after: "daarna",
			pref_title: "Voorkeursset: levert en laadt eerst als één set genoeg is",
			rank: "Volgorde",
			rank_v: "leveren {deliver} · laden {charge}",
			group: "Groep",
			group_by_phase: "Per fase",
			group_hint_phase: "Sets op dezelfde fase delen een groep van 16 A, tenzij je bij Instellingen een groepszekering invult.",
			group_hint_own: "Sets in groep {group} delen één groep; de zekering is de groepszekering bij Instellingen (leeg: 16 A).",
			fuse_phase: "op {phase}",
			fuse_group: "groep {group}",
			fuse_unknown: "sets zonder fase",
			fuse_all: "alle sets samen",
			fuse_capped: "{sets}: samen max. {w}, groep van {a} A {where}.",
			fuse_capped_default: "{sets}: samen max. {w}, groep van {a} A {where} (standaard; aan te passen per set of bij Instellingen)."
		},
		settings: /* @__PURE__ */ JSON.parse("{\"title\":\"Instellingen\",\"groups\":{\"battery\":\"Accu en grenzen\",\"sources\":\"Bronnen\",\"tariffs\":\"Tarieven\",\"planner\":\"Planner\",\"corrections\":\"Grote verbruikers\",\"testing\":\"Testfase\",\"vacation\":\"Vakantie\",\"house\":\"Apparaten\"},\"default\":\"standaard: {value}\",\"none\":\"leeg\",\"yes\":\"aan\",\"no\":\"uit\",\"more\":\"Meer uitleg over {label}\",\"readonly\":\"Alleen een beheerder kan instellingen wijzigen.\",\"reload_note\":\"Wijzigingen in deze groep bewaar je samen; ZEPHYR start daarna kort opnieuw.\",\"supplier_note\":\"Met een leverancier gelden de bedragen uit de tarieventabel ({source}). Een leeg veld volgt de tabel; vul een eigen bedrag in om het te overschrijven.\",\"status\":{\"unset\":\"niet ingesteld\",\"missing\":\"niet gevonden: {entities}\",\"ok\":\"werkt\",\"interval\":\"meldt elke {s} s\",\"slots\":\"{n} prijzen in de sensor\",\"unavailable\":\"niet beschikbaar\",\"climate\":\"{mode} · {action}\",\"no_step\":\"nog geen meting\",\"steps\":\"elke {every} een stap van {kwh} kWh\",\"no_prices\":\"Deze sensor heeft geen prijzen voor vandaag/morgen; de planner kan niet plannen.\",\"supplier_all_in\":\"Dit is de all-in prijs van je leverancier. ZEPHYR heeft de kale marktprijs nodig (Nord Pool, ENTSO-e of EnergyZero) en rekent de prijs van je leverancier zelf uit. Kies een marktbron en bij Tarieven je leverancier.\"},\"own\":\"Eigen tarieven\",\"options\":{\"single\":\"Eén sensor (afname − teruglevering)\",\"import_export\":\"Twee sensoren (afname en teruglevering)\",\"heat\":\"Verwarmen\",\"cool\":\"Koelen\",\"dry\":\"Drogen\",\"fan_only\":\"Ventileren\",\"heat_cool\":\"Verwarmen/koelen\",\"auto\":\"Automatisch\",\"off\":\"Uit\",\"curtail_off\":\"Uit (gaat het net op, kost geld)\",\"curtail_external\":\"Ander systeem knijpt af\",\"curtail_zephyr\":\"ZEPHYR knijpt af\",\"indicative\":\"Indicatief (alleen tonen)\",\"use\":\"Meerekenen\",\"low\":\"Laag (voorzichtig)\",\"mid\":\"Midden\",\"1\":\"1 fase\",\"3\":\"3 fasen\",\"23\":\"23:00–07:00 (meest gebruikt)\",\"21\":\"21:00–07:00\",\"NL\":\"Nederland\",\"BE\":\"België\",\"VL\":\"Vlaanderen\",\"WAL\":\"Wallonië\",\"BRU\":\"Brussel\"},\"fields\":{\"min_soc\":{\"label\":\"Minimaal laadpercentage\",\"help\":\"Hieronder levert de accu niet meer.\",\"more\":\"Standaard 10 %, het advies van Zendure. Lager geeft meer bruikbare energie, maar dan kan de accu problemen krijgen met laden.\"},\"max_soc\":{\"label\":\"Maximaal laadpercentage\",\"help\":\"Hierboven laadt de accu niet verder.\",\"more\":\"Standaard 100 %: de hele accu is bruikbaar en de set haalt vanzelf geregeld 100 %, wat de SOC-meting gelijk zet en de cellen balanceert.\"},\"p1_source\":{\"label\":\"P1-meting\",\"help\":\"Eén sensor met het netto vermogen, of afname en teruglevering apart.\",\"more\":\"Kies Eén sensor als je meter één vermogen geeft dat negatief wordt bij teruglevering (meestal bij een P1-dongle zoals HomeWizard). Kies Afname en teruglevering bij twee aparte sensoren (DSMR-integratie). Hoe vaker de meter meldt, hoe beter: DSMR 5 meldt elke seconde, DSMR 4 elke 10 s. Meldt de meter langer dan 10 s niets, dan stopt ZEPHYR veilig.\"},\"p1_entity\":{\"label\":\"P1-sensor (netto)\",\"help\":\"Vermogen van het net: + = afname, − = teruglevering.\",\"more\":\"Een vermogenssensor in W of kW, positief bij afname. Bijvoorbeeld Active power van een HomeWizard P1-meter. Niet de kWh-teller.\"},\"p1_import_entity\":{\"label\":\"P1 afname\",\"help\":\"Vermogen dat uit het net komt.\",\"more\":\"Bijvoorbeeld Power consumption van de DSMR-integratie (in kW of W). ZEPHYR rekent afname − teruglevering.\"},\"p1_export_entity\":{\"label\":\"P1 teruglevering\",\"help\":\"Vermogen dat naar het net gaat.\",\"more\":\"Bijvoorbeeld Power production van de DSMR-integratie. Hoort bij dezelfde meter als de afname-sensor.\"},\"price_entity\":{\"label\":\"Prijssensor\",\"help\":\"Kies de kale marktprijs (zonder btw en opslag): Nord Pool, ENTSO-e of EnergyZero. Je leverancier en zijn opslag kies je bij Tarieven.\",\"more\":\"Bijvoorbeeld de Nord Pool-integratie (Marketplace), de Nord Pool-integratie van HA, of de ENTSO-e-integratie (Marketplace; de sensor *Average electricity price*, met btw 0 en zonder prijssjabloon). Gebied NL, prijzen per kwartier zonder belasting: ZEPHYR telt opslag, belasting en btw zelf op. De prijzen van morgen komen rond 13:00. Zonder prijssensor maakt ZEPHYR geen plan en houdt het alleen de meter op nul.\"},\"solar_forecast_entity\":{\"label\":\"Zonneverwachting\",\"help\":\"Solcast: kies één sensor (vandaag of morgen); ZEPHYR vindt de andere dagen zelf. Met detail per half uur. Leeg: de zonneverwachting uit het Energie-dashboard van HA.\",\"more\":\"Aanrader: Solcast (gratis voor thuis), het meest precies per half uur. Kies Voorspelling vandaag of Voorspelling morgen; ZEPHYR leest de andere dag er zelf bij. Niet Resterend vandaag (dat heeft geen detail per half uur). Leeg laten werkt met elke bron in het Energie-dashboard (Forecast.Solar, Open-Meteo …), per uur. Zonder verwachting neemt de planner de opbrengst van gisteren.\"},\"excluded_energy_entity\":{\"label\":\"Airco: energieteller\",\"help\":\"kWh-teller van een verbruiker die niet uit de accu mag.\",\"more\":\"Een kWh-teller van alleen de airco, bijv. van een slimme stekker of tussenmeter, of de energiesensor van de airco-integratie. ZEPHYR levert niet voor de airco zolang die in een geblokkeerde stand draait; de rest van het huis komt wel uit de accu.\"},\"excluded_climate_entity\":{\"label\":\"Airco: klimaatentiteit\",\"help\":\"Zegt direct of hij draait en in welke stand.\",\"more\":\"De climate-entiteit van de airco. Daarmee ziet ZEPHYR direct of hij aan staat en of hij verwarmt of koelt. Zonder: de airco komt nooit uit de accu en een stop merkt ZEPHYR pas aan de teller.\"},\"excluded_hvac_modes\":{\"label\":\"Airco: niet uit de accu bij\",\"help\":\"Standen waarin de accu de airco niet voedt.\",\"more\":\"Standaard verwarmen: in de winter verbruikt de airco veel, en stroom uit het net is dan vaak goedkoper dan uit de accu. Kies ook koelen als de airco nooit uit de accu mag.\"},\"cost_import_counters\":{\"label\":\"Tellers afname\",\"help\":\"De kWh-tellers van je slimme meter (tarief 1 en 2).\",\"more\":\"Kies beide kWh-tellers van je slimme meter: Energy consumption (tarif 1) en (tarif 2). Dit is preciezer dan het vermogen optellen; voor het kostenlogboek en de besparing.\"},\"cost_export_counters\":{\"label\":\"Tellers teruglevering\",\"help\":\"De kWh-tellers voor teruglevering (tarief 1 en 2).\",\"more\":\"Kies beide terugleveringstellers: Energy production (tarif 1) en (tarif 2). Voor het kostenlogboek.\"},\"tariff_supplier\":{\"label\":\"Energieleverancier\",\"help\":\"Je leverancier uit de centrale tarieventabel, of eigen tarieven.\",\"more\":\"Staat je leverancier in de lijst, kies die: energiebelasting, btw, opslagen en zonnebonus komen dan uit de tabel en lopen mee met nieuwe tarieven. Elke opslag hieronder kun je overschrijven. Staat hij er niet in, kies Eigen tarieven en vul je opslagen in.\"},\"tariff_markup_import\":{\"label\":\"Inkoopvergoeding\",\"help\":\"Bovenop de marktprijs, zonder btw. Leeg = de tabel.\",\"more\":\"Wat de leverancier per kWh bovenop de marktprijs rekent, zonder btw. Leeg: de waarde van je leverancier uit de tabel (die staat erbij, met bron en datum). Bij Eigen tarieven: leeg = 0.\"},\"tariff_markup_export\":{\"label\":\"Opslag teruglevering\",\"help\":\"Bij de marktprijs opgeteld (negatief = kosten), zonder btw. Leeg = de tabel.\",\"more\":\"Wat je per teruggeleverde kWh buiten de saldering bovenop de marktprijs krijgt, zonder btw. Houdt je leverancier iets in (verkoopvergoeding), vul het negatief in, bijv. −0,02. Leeg: de waarde uit de tabel.\"},\"tariff_markup_export_in_saldo\":{\"label\":\"Opslag teruglevering binnen saldering\",\"help\":\"Tot 2027, zonder btw. Leeg = de tabel.\",\"more\":\"Wat je per teruggeleverde kWh binnen de saldering bovenop de marktprijs krijgt, zonder btw. Meestal gelijk aan de inkoopvergoeding (de leverancier geeft die terug). Leeg: de waarde uit de tabel, anders de inkoopvergoeding.\"},\"tariff_certificates_kwh\":{\"label\":\"Certificaten groene stroom en WKK\",\"help\":\"Bijdrage van je leverancier per kWh, excl. btw.\",\"more\":\"Vlaamse leveranciers rekenen per kWh een bijdrage voor groenestroom- en WKK-certificaten, meestal rond 1,5 ct/kWh (0,015 €/kWh). Je vindt hem op de tariefkaart. Leeg: de waarde uit de tarieventabel.\"},\"tariff_fixed_month\":{\"label\":\"Vaste kosten per maand\",\"help\":\"Leveringskosten en netbeheer min heffingskorting.\",\"more\":\"Vaste leveringskosten + netbeheerkosten − vermindering energiebelasting, per maand en inclusief btw. Staat op je jaarafrekening of tariefkaart. Alleen voor het kostenlogboek; verandert het plan niet.\"},\"tariff_advance_month\":{\"label\":\"Termijnbedrag per maand\",\"help\":\"Je maandelijkse voorschot.\",\"more\":\"Het bedrag dat je elke maand vooruitbetaalt aan je energieleverancier, inclusief btw. Besparing laat zien of de rekening deze maand naar verwachting lager of hoger uitkomt. Leeg = niet vergelijken.\"},\"plan_wear_cost\":{\"label\":\"Slijtagekosten\",\"help\":\"Per kWh door de accu.\",\"more\":\"Standaard € 0,01 per kWh. Samen met de kosten per laadstart was dat bij terugrekenen op het vorige jaar het goedkoopst, slijtage meegerekend. De volle slijtage is ongeveer de aanschafprijs gedeeld door wat de accu in zijn leven levert (bijv. € 3.000 / 6.000 cycli / 10 kWh ≈ € 0,05). Hoger = de accu werkt alleen bij grotere prijsverschillen.\"},\"plan_grid_charge_cost\":{\"label\":\"Drempel laden uit het net\",\"help\":\"Minimale winst per kWh om uit het net te laden.\",\"more\":\"Standaard € 0,01. Laden uit het net gebeurt alleen als het per kWh minstens zoveel oplevert, na verlies en slijtage. Hoger = minder vaak laden uit het net voor een klein voordeel.\"},\"plan_charge_start_cost\":{\"label\":\"Kosten per laadstart\",\"help\":\"Per start van laden uit het net.\",\"more\":\"Standaard € 0,02. Telt alleen mee in de keuze van de planner, niet in de kosten. Een aaneengesloten laadblok betaalt hem één keer, losse blokjes elk opnieuw. Hoger = minder losse laadblokjes.\"},\"plan_allow_export\":{\"label\":\"Overschot slim terugleveren\",\"help\":\"ZEPHYR mag stroom uit de accu aan het net leveren als dat meer oplevert dan het later kost.\",\"more\":\"Twee momenten. Komen er negatieve prijzen aan, dan levert ZEPHYR de accu vooraf terug op de duurste momenten en laadt hij hem tijdens de negatieve prijzen vol. Zit er meer in de accu dan nodig is tot de zon het overneemt (bijvoorbeeld 50 % terwijl 20 % genoeg is), dan levert hij het verschil terug, alleen als de verwachting zeker genoeg is. Hij rekent met ± 15 % verlies en slijtage. Met saldering (tot 2027) levert het zelden iets op. Standaard uit.\"},\"plan_load_margin\":{\"label\":\"Laadmarge\",\"help\":\"Rekenen met meer verbruik dan geleerd.\",\"more\":\"Standaard 0 %; 5–15 % als de accu op drukke avonden te vroeg leeg is. De planner rekent dan met zoveel meer verbruik dan geleerd.\"},\"plan_buffer\":{\"label\":\"Buffer\",\"help\":\"Deel van de accu dat de planner niet inplant.\",\"more\":\"Standaard 0 %; bijv. 10 % als je een reserve wilt voor onverwacht verbruik. De planner plant dit deel niet in; de regelaar mag het wel gebruiken als het verbruik hoger uitvalt. Daarna vult de planner het bij als dat goedkoop kan.\"},\"plan_buffer_release\":{\"label\":\"Buffer gebruiken bij goedkoop bijladen binnen\",\"help\":\"Uren: valt er binnen deze tijd goedkoop bij te laden, dan mag het plan de buffer gebruiken. 0 = nooit.\",\"more\":\"Standaard 8 uur. Op een dure avond levert de accu dan ook uit de buffer, als er binnen deze tijd zo goedkoop bijgeladen kan worden dat het loont (ook na rendement, slijtage en € 0,05 marge). Het plan laadt de buffer daarna weer bij. 0 = de buffer blijft altijd staan.\"},\"live_off_after_restart\":{\"label\":\"Live sturen uit na een herstart (testfase)\",\"help\":\"Uit (standaard): na een herstart komt live sturen vanzelf terug zodra de P1 meldt en de sets online zijn (als het aan stond). Aan: het blijft uit en je zet het zelf weer aan.\",\"more\":\"Standaard uit: na een herstart komt live sturen vanzelf terug. Aan alleen tijdens het testen, als je na elke herstart eerst wilt kijken voordat ZEPHYR de accu weer stuurt.\"},\"vacation_when_away\":{\"label\":\"Vakantie als niemand thuis is\",\"help\":\"Vanzelf aan na 24 uur zonder iemand thuis.\",\"more\":\"Na 24 uur zonder iemand thuis (zone.home = 0) gaat vakantie vanzelf aan: de planner rekent dan met weinig verbruik. Uit zodra er iemand terug is. Werkt alleen als telefoons met de HA-app hun locatie delen.\"},\"workday_entity\":{\"label\":\"Werkdagsensor\",\"help\":\"Feestdagen tellen als weekenddag.\",\"more\":\"Installeer de integratie Workday (land NL) en kies de sensor. Dan tellen feestdagen als weekenddag in het verbruiksprofiel. Zonder sensor zijn maandag t/m vrijdag werkdagen.\"},\"curtail_negative\":{\"label\":\"Zonne-overschot bij negatieve prijs\",\"help\":\"Wat er met zonne-overschot gebeurt als de terugleverprijs onder nul is. Uit: het gaat het net op en kost geld, de planner maakt eerst ruimte in de accu. Ander systeem: een omvormerbegrenzer knijpt zelf af. ZEPHYR: ZEPHYR blokkeert teruglevering van de eigen panelen van de sets en knijpt de omvormers hieronder af.\",\"more\":\"Met saldering (tot 2027) is de terugleverprijs zelden negatief. Zonder saldering gebeurt het op zonnige middagen in voorjaar en zomer. Kies ZEPHYR als je omvormer via HA te begrenzen is (bijv. SolarEdge via Modbus), Ander systeem als iets anders dat al doet.\"},\"solar_energy_entities\":{\"label\":\"Tellers zonnepanelen\",\"help\":\"Oplopende kWh-tellers van je omvormers, worden opgeteld.\",\"more\":\"De oplopende kWh-tellers van je omvormers, bijv. Lifetime energy van SolarEdge; meerdere (omvormer plus micro-omvormers) worden opgeteld. Dezelfde als in het Energie-dashboard bij Zonnepanelen. Gebruikt voor het huisverbruik, het kostenlogboek en het bijstellen van de zonneverwachting. Is één teller even onbekend, dan slaat ZEPHYR die meting over.\"},\"solar_power_entities\":{\"label\":\"Zonnepanelen-vermogen\",\"help\":\"Vermogenssensoren (W) van omvormers, worden opgeteld.\",\"more\":\"Vermogen in W van omvormers die niet aan een Zendure-set hangen, bijv. AC power van SolarEdge; meerdere worden opgeteld. Niet de PV van de Zendure-set zelf: die leest ZEPHYR al. Leeg: ZEPHYR schat het uit de zonnepanelen-teller (grover, loopt achter).\"},\"curtail_in_shadow\":{\"label\":\"Ook afknijpen in schaduwmodus\",\"help\":\"Uit: in schaduwmodus berekent ZEPHYR het afknijpen alleen en schrijft niets naar de omvormer.\",\"more\":\"Zet aan als een ander systeem de accu stuurt en ZEPHYR alleen de omvormer afknijpt. Buiten een negatieve prijs laat ZEPHYR de omvormer los: alleen een eigen begrenzing zet hij terug op 100 %, en de schakelaar wisselt hij alleen als de prijs omslaat.\"},\"calibration_days\":{\"label\":\"Kalibratie na dagen\",\"help\":\"Na zoveel dagen zonder 100 % laadt de planner de accu vol en laat hij de set kalibreren.\",\"more\":\"Standaard 21 dagen; 0 = uit. Hoe langer de accu niet vol was, hoe verder de packs uit elkaar lopen. Vanaf de helft van deze dagen zoekt de planner een goedkoop moment of zon om vol te laden; op de laatste dag moet het.\"},\"price_forecast_entity\":{\"label\":\"Prijsvoorspelling\",\"help\":\"Optioneel: een sensor van jeroen.nl of DynTarNL, om voorbij de bekende prijzen te kijken.\",\"more\":\"Installeer ha-jeroen-nl (met je eigen API-sleutel van jeroen.nl) of DynTarNL (zonder sleutel), allebei uit de Marketplace, en kies hier een sensor van die integratie. Met een DynTarNL-sensor rekent de planner met de verwachting van DynTarNL. ZEPHYR haalt zelf niets op bij jeroen.nl of DynTarNL. Alleen voorspelde kwartieren na de laatste bekende prijs worden gebruikt; de bekende prijzen blijven leidend. Staan beide integraties erin, dan houdt ZEPHYR bij welke voorspelling beter was (Diagnose).\"},\"price_forecast_mode\":{\"label\":\"Gebruik in het plan\",\"help\":\"Indicatief: het plan blijft gelijk. Meerekenen: de planner plant met de voorspelling.\",\"more\":\"Indicatief: de diagnose vergelijkt het plan met en zonder voorspelling. Meerekenen: de planner kijkt ook naar de voorspelde dagen (standaard de dag na de bekende prijzen, dus na ongeveer 13:00 overmorgen). Het niveau van de voorspelling kan ernaast zitten, de tendens is meestal duidelijk; met de waarde Laag blijft de planner voorzichtig. Blokken op voorspelde kwartieren blijven indicatief en tellen niet mee in de totalen. De opgeslagen voorspellingen geven na ongeveer 6 weken een terugrekening.\"},\"price_forecast_days\":{\"label\":\"Voorspelde dagen\",\"help\":\"Hoeveel dagen voorbij de laatste bekende prijs.\",\"more\":\"Standaard 1: vóór ongeveer 13:00 staat de voorspelling in voor morgen; daarna komt overmorgen erbij. 0 = de voorspelling alleen opslaan voor de kwaliteitscijfers.\"},\"price_forecast_value\":{\"label\":\"Waarde uit de band\",\"help\":\"Laag is voorzichtig: niet laden op een optimistische verwachting.\",\"more\":\"jeroen.nl geeft een band van 80 % (p10–p90). Laag gebruikt p10 voor inkoop en teruglevering, zodat de planner niet laadt voor, of energie vasthoudt voor, een piek die misschien niet komt. Midden gebruikt de verwachte waarde. Zonder band geldt de verwachte waarde.\"},\"price_forecast_anchor\":{\"label\":\"Aansluiten op bekende prijzen\",\"help\":\"Verwachting naar het niveau van de laatste echte prijzen.\",\"more\":\"Een verwachting van gisteren kan een dag te duur of te goedkoop zijn. ZEPHYR meet het verschil tussen de laatste 6 uur echte prijzen en wat de verwachting voor die uren zei, en schuift de verwachting daarmee op: het volle verschil bij het eerste onbekende kwartier, na 24 uur niets meer. Zo is er geen trap om middernacht. Uit: ZEPHYR meet alleen of het zou helpen (diagnose: mean_error_anchored).\"},\"price_forecast_epex\":{\"label\":\"EpexPredictor meten\",\"help\":\"Een extra prijsverwachting, alleen gemeten.\",\"more\":\"EpexPredictor is een open-source voorspelling van de EPEX-prijs op weer, wind en zon (github.com/b3nn0/EpexPredictor). Aan: ZEPHYR vraagt elke 6 uur de verwachting op bij de gratis openbare dienst en bewaart één berekening per dag. In Diagnose staat hij naast jeroen.nl en DynTarNL, gemeten op dezelfde kwartieren. De planner gebruikt hem niet. Na 14 dagen zie je welke bron het best werkt. De dienst geeft geen garantie en kan stoppen.\"},\"p1_l1_entity\":{\"label\":\"Vermogen fase L1\",\"help\":\"Optioneel: vermogen op fase L1. Bij twee P1-sensoren de afname op L1.\",\"more\":\"Alleen voor de diagnose (wat het net per fase doet als sets schakelen) en later om de fase van elke set te herkennen. Bijvoorbeeld Power consumption phase L1 van de DSMR-integratie, of Active power L1 van een HomeWizard-meter.\"},\"p1_l1_export_entity\":{\"label\":\"Teruglevering fase L1\",\"help\":\"Optioneel: vermogen naar het net op fase L1.\",\"more\":\"Hoort bij de afname-sensor van dezelfde fase, bijvoorbeeld Power production phase L1 van de DSMR-integratie.\"},\"p1_l2_entity\":{\"label\":\"Vermogen fase L2\",\"help\":\"Optioneel: vermogen op fase L2. Bij twee P1-sensoren de afname op L2.\",\"more\":\"Alleen voor de diagnose (wat het net per fase doet als sets schakelen) en later om de fase van elke set te herkennen. Bijvoorbeeld Power consumption phase L1 van de DSMR-integratie, of Active power L1 van een HomeWizard-meter.\"},\"p1_l2_export_entity\":{\"label\":\"Teruglevering fase L2\",\"help\":\"Optioneel: vermogen naar het net op fase L2.\",\"more\":\"Hoort bij de afname-sensor van dezelfde fase, bijvoorbeeld Power production phase L1 van de DSMR-integratie.\"},\"p1_l3_entity\":{\"label\":\"Vermogen fase L3\",\"help\":\"Optioneel: vermogen op fase L3. Bij twee P1-sensoren de afname op L3.\",\"more\":\"Alleen voor de diagnose (wat het net per fase doet als sets schakelen) en later om de fase van elke set te herkennen. Bijvoorbeeld Power consumption phase L1 van de DSMR-integratie, of Active power L1 van een HomeWizard-meter.\"},\"p1_l3_export_entity\":{\"label\":\"Teruglevering fase L3\",\"help\":\"Optioneel: vermogen naar het net op fase L3.\",\"more\":\"Hoort bij de afname-sensor van dezelfde fase, bijvoorbeeld Power production phase L1 van de DSMR-integratie.\"},\"grid_phases\":{\"label\":\"Aansluiting\",\"help\":\"Hoeveel fasen je netaansluiting heeft.\",\"more\":\"Staat op de meter of in de meterkast: 1×35 A is 1 fase, 3×25 A is 3 fasen. Bij 3 fasen kun je per fase een sensor kiezen; die gebruikt ZEPHYR voor de diagnose en later om de fase van elke set te herkennen.\"},\"target_grid_deliver\":{\"label\":\"Doelwaarde net bij leveren\",\"help\":\"Waar de accu op mikt terwijl hij levert. Een klein positief getal houdt je meter aan de afnamekant.\",\"more\":\"Standaard +5 W. Zie ook de uitleg bij Doel op het net.\"},\"target_grid_charge\":{\"label\":\"Doelwaarde net bij laden\",\"help\":\"Waar de accu op mikt terwijl hij laadt uit zon. Negatief = een klein beetje teruglevering, zodat er geen netstroom de accu in gaat.\",\"more\":\"Standaard −30 W. Boven 0 laadt de accu voor dat aantal watt uit het net.\"},\"max_charge_power\":{\"label\":\"Max. laadvermogen (totaal)\",\"help\":\"Alle sets samen, in W. Leeg = automatisch: de som van wat de sets melden.\",\"more\":\"Handig om onder de groep- of hoofdzekering te blijven. ZEPHYR verdeelt dit totaal over de sets; elke set houdt zijn eigen maximum. Ook als entiteit (0 = automatisch), zodat een automatisering het kan wisselen.\"},\"max_deliver_power\":{\"label\":\"Max. leververmogen (totaal)\",\"help\":\"Alle sets samen, in W. Leeg = automatisch: de som van wat de sets melden.\",\"more\":\"ZEPHYR verdeelt dit totaal over de sets; elke set houdt zijn eigen maximum. Ook als entiteit (0 = automatisch).\"},\"solar_start_power\":{\"label\":\"Startdrempel\",\"help\":\"Gemiddeld overschot voordat het laden begint.\",\"more\":\"Gemiddeld overschot over het startvenster voordat het laden begint. Standaard 250 W. 0 = starten zodra het overschot boven het minimumvermogen ligt.\"},\"solar_start_window\":{\"label\":\"Startvenster\",\"help\":\"Over hoeveel seconden het overschot wordt gemiddeld.\",\"more\":\"Over hoeveel seconden het overschot wordt gemiddeld. Standaard 30 s. Langer = rustiger, maar later starten bij een korte zonnige periode.\"},\"solar_stop_delay\":{\"label\":\"Stopvertraging\",\"help\":\"Hoe lang je meer dan 50 W afneemt voordat het laden stopt.\",\"more\":\"Hoe lang je meer dan 50 W afneemt voordat het laden stopt. Een korte dip zet het laden op het minimum in plaats van uit. Standaard 30 s. 0 = meteen stoppen.\"},\"solar_min_on\":{\"label\":\"Minimale aan-tijd\",\"help\":\"Na een start blijft de accu minstens zo lang laden.\",\"more\":\"Na een start blijft de accu minstens zo lang laden (op het minimum). Vol of een wissel in het plan stopt het laden wel. Standaard 5 min 0 = uit.\"},\"main_fuse\":{\"label\":\"Hoofdzekering\",\"help\":\"Ampère per fase van je hoofdzekering. Leeg = volgens je aansluiting: 35 A bij 1 fase, 25 A bij 3 fasen.\",\"more\":\"Staat op de meter of in de meterkast; in Nederland meestal 1 × 35 A of 3 × 25 A. Alleen tijdens laden uit het net (plan L of snel laden): ZEPHYR houdt de stroom per fase onder hoofdzekering × marge. Gaat het huis er langer dan 5 s boven, dan laadt de accu minder; na 60 s rustig weer stapsgewijs meer. ZEPHYR verlaagt alleen het eigen laden; wat het huis zelf trekt, kan het niet begrenzen.\"},\"fuse_margin\":{\"label\":\"Marge op de zekering\",\"help\":\"Welk deel van de hoofdzekering ZEPHYR mag gebruiken bij laden uit het net.\",\"more\":\"Standaard 90 %. Bij 35 A is dat 31,5 A, ongeveer 7,25 kW op één fase. Geldt alleen tijdens laden uit het net.\"},\"max_grid_import\":{\"label\":\"Maximale netafname\",\"help\":\"Optioneel, in W: de totale afname die ZEPHYR niet overschrijdt tijdens laden uit het net. Leeg = geen grens.\",\"more\":\"Tijdens laden uit het net houdt ZEPHYR de totale afname (huis + accu) onder deze waarde door minder te laden. ZEPHYR verlaagt alleen het eigen laden: wat het huis of een laadpaal zelf trekt, kan het niet begrenzen. De hoofdzekering wordt altijd bewaakt (leeg = 35 A bij 1 fase, 25 A bij 3 fasen, × de marge); de laagste grens telt. Bij een capaciteitstarief voorkomt dit dat de accu je piek verhoogt; het verlaagt de piek niet. Voorbeeld: 1 × 35 A ≈ 7.000 W met marge; laadt je auto met 7,4 kW, vul dan bijv. 7.000 W in.\"},\"swap_kwh\":{\"label\":\"Minimaal verschil om te wisselen\",\"help\":\"Een set die stilstaat neemt het werk pas over als hij zoveel kWh meer inhoud heeft (leveren) of minder (laden), en minstens 5 procentpunt verschilt. Dit voorkomt steeds wisselen: elke wissel is een start. Geldt niet voor de voorkeursset.\",\"more\":\"Voorbeeld: twee sets van 1,92 kWh. Set A levert en staat op 50 % (0,96 kWh), set B staat stil op 72 % (1,38 kWh): 0,42 kWh en 22 punten verschil, B neemt het over. Op 65 % (0,08 kWh verschil) gebeurt er nog niets. Met 0,4 kWh wisselen drie sets van 1,92 kWh bij 200 W nachtverbruik ongeveer 3 keer per nacht in plaats van ~19 keer. 0 = alleen de 5 procentpunt.\"},\"group_fuse\":{\"label\":\"Groep van de sets\",\"help\":\"Leeg: per fase een groep van 16 A (sets op verschillende fasen zitten nooit op één groep). Ingevuld zonder groep per set: alle sets samen op één groep van zoveel A.\",\"more\":\"Geef je de sets bij Sets een groep (A–D), dan delen de sets in dezelfde groep hun zekering, en is dit getal de zekering per groep. Sets met een onbekende fase tellen samen als één groep. Per groep laden en leveren de sets samen niet meer dan groep × 230 V × marge (16 A: ongeveer 3,7 kW bij 100 %).\"},\"p1_l1_current_entity\":{\"label\":\"Stroom fase L1\",\"help\":\"Optioneel: de stroom (A) op fase L1, bijv. Stroom fase 1 van de HomeWizard P1.\",\"more\":\"Het nauwkeurigst voor de bewaking van de hoofdzekering. Zonder stroomsensor rekent ZEPHYR vermogen ÷ spanning.\"},\"p1_l2_current_entity\":{\"label\":\"Stroom fase L2\",\"help\":\"Optioneel: de stroom (A) op fase L2.\",\"more\":\"Zie Stroom fase L1.\"},\"p1_l3_current_entity\":{\"label\":\"Stroom fase L3\",\"help\":\"Optioneel: de stroom (A) op fase L3.\",\"more\":\"Zie Stroom fase L1.\"},\"p1_l1_voltage_entity\":{\"label\":\"Spanning fase L1\",\"help\":\"Optioneel: de spanning (V) op fase L1.\",\"more\":\"Zonder stroomsensor rekent ZEPHYR de stroom als vermogen ÷ deze spanning; zonder spanning met 230 V.\"},\"p1_l2_voltage_entity\":{\"label\":\"Spanning fase L2\",\"help\":\"Optioneel: de spanning (V) op fase L2.\",\"more\":\"Zie Spanning fase L1.\"},\"p1_l3_voltage_entity\":{\"label\":\"Spanning fase L3\",\"help\":\"Optioneel: de spanning (V) op fase L3.\",\"more\":\"Zie Spanning fase L1.\"},\"tariff_fixed_supply\":{\"label\":\"Leveringstarief (incl. btw)\",\"help\":\"Per kWh, zoals op je tarievenblad (normaal of enkeltarief), zonder energiebelasting.\",\"more\":\"Vul de bedragen per kWh uit je contract of tarievenblad in. Het leveringstarief is zonder energiebelasting; die rekent ZEPHYR zelf mee (uit de tarieventabel, ook de wijziging van 2027). ZEPHYR rekent de btw eruit met het tarief van die dag.\"},\"tariff_fixed_supply_offpeak\":{\"label\":\"Daltarief (incl. btw)\",\"help\":\"Optioneel: per kWh in de daluren. Leeg = enkeltarief.\",\"more\":\"Daluren: zie het veld Daluren.\"},\"tariff_offpeak_from\":{\"label\":\"Daluren\",\"help\":\"Wanneer het daltarief geldt op werkdagen; het weekend is altijd dal.\",\"more\":\"De meeste netbeheerders: 23:00–07:00. Sommige leveranciers rekenen 21:00–07:00. Feestdagen tellen niet als dal.\"},\"tariff_fixed_feed_in\":{\"label\":\"Terugleververgoeding\",\"help\":\"Wat je per teruggeleverde kWh ontvangt (buiten de saldering). Leeg = nog onbekend.\",\"more\":\"Zonder vergoeding rekent ZEPHYR teruglevering buiten de saldering op € 0 en vraagt hij erom. Er komt geen btw bij.\"},\"tariff_fixed_feed_in_cost\":{\"label\":\"Terugleverkosten (incl. btw)\",\"help\":\"Optioneel: kosten per teruggeleverde kWh. Leeg = 0.\",\"more\":\"Rekent je leverancier terugleverkosten als vast bedrag per maand of per staffel, laat dit veld dan leeg.\"},\"min_power_deliver\":{\"label\":\"Kleinste leververmogen\",\"help\":\"Optioneel, in W: hieronder stopt de set met leveren. Leeg = de standaard van het model.\",\"more\":\"Een set levert pas stabiel boven een bepaald vermogen. Daaronder stopt ZEPHYR de set in plaats van te blijven zweven. De standaard komt uit het model (2400 AC+: 50 W leveren, 100 W laden; onbekend: 100 W). Lager dan de bodem van het model wordt geweigerd.\"},\"min_power_charge\":{\"label\":\"Kleinste laadvermogen\",\"help\":\"Optioneel, in W: hieronder stopt de set met laden. Leeg = de standaard van het model.\",\"more\":\"Laden heeft vaak meer nodig dan leveren voor het stabiel loopt. De standaard komt uit het model (2400 AC+: 100 W). Lager dan de bodem van het model wordt geweigerd.\"},\"min_power_restart_margin\":{\"label\":\"Herstartmarge\",\"help\":\"In W: na een stop moet de vraag zoveel boven het minimaal vermogen liggen voor de set weer start.\",\"more\":\"Voorkomt aan-uit schakelen rond het minimaal vermogen. Met 100 W minimaal vermogen en 50 W marge start de set weer bij 150 W. 0 = geen marge.\"},\"all_sets_active\":{\"label\":\"Alle sets tegelijk laten werken\",\"help\":\"Uit: één set doet het werk en de volgende springt pas bij als die bijna op zijn maximum zit. Aan: alle sets delen het werk zodra er genoeg vraag is om elke set zijn minimaal vermogen te geven.\",\"more\":\"Voorbeeld met drie sets, elk met een minimaal vermogen van 50 W en een maximum van 800 W. Uit: bij 500 W levert één set alles; pas rond 680 W (85 % van 800 W) start de tweede, met een koude start (bij een 800 Plus ±17 s). Aan: vanaf 150 W werken alle drie (elk 50 W of meer), bij 120 W twee, onder 100 W één. Voordeel: een piek, zoals een waterkoker, wordt meteen opgevangen, zonder te wachten op een set die moet opstarten. Nadeel: de sets werken vaker op laag vermogen, met een lager rendement. Staat er een voorkeursset of gelijk vermogen ingesteld, dan gaat deze optie daarvoor: alle sets werken samen.\"},\"equal_power\":{\"label\":\"Gelijk vermogen per set\",\"help\":\"Meerdere sets: elke werkende set krijgt hetzelfde vermogen. Gelijk, maar nooit boven het maximum van een set: wat een set niet kwijt kan, gaat naar de andere.\",\"more\":\"Normaal volgt het aandeel de capaciteit en de SOC van elke set, zodat de sets gelijk blijven. Met gelijk vermogen krijgt elke set hetzelfde; ze lopen dan uit elkaar tot er een zijn grens haalt. Voorbeeld: 2000 W leveren met een 800 Plus (max. 800 W) en een 1600 (max. 1600 W): gelijk zou 1000 + 1000 zijn, het wordt 800 + 1200. Zonder deze optie volgt het deel de capaciteit en de SOC (bij 1000 W en gelijke SOC ongeveer 330 W voor de 1,92 kWh en 670 W voor de 3,84 kWh).\"},\"tariff_country\":{\"label\":\"Land\",\"help\":\"De leveranciers van dit land.\",\"more\":\"ZEPHYR toont alleen leveranciers van dit land. Leeg: het land van de gekozen leverancier, anders het land van Home Assistant (NL als dat geen NL of BE is).\"},\"tariff_region\":{\"label\":\"Gewest\",\"help\":\"Vlaanderen, Wallonië of Brussel.\",\"more\":\"In België verschillen nettarieven en heffingen per gewest. Alleen Vlaanderen heeft voorlopig een capaciteitstarief.\"},\"tariff_grid_area\":{\"label\":\"Netgebied\",\"help\":\"Het gebied van je netbeheerder.\",\"more\":\"Het netgebied bepaalt de nettarieven en in Vlaanderen het capaciteitstarief (€ per kW van je gemiddelde maandpiek).\"},\"peak_shaving\":{\"label\":\"Kwartierpiek afvlakken\",\"help\":\"Houdt je kwartierafname onder de doelpiek (capaciteitstarief).\",\"more\":\"Vlaanderen rekent het gemiddelde van je laatste 12 maandpieken; een maandpiek is je hoogste gemiddelde afname over één kwartier, minstens 2,5 kW. ZEPHYR telt het lopende kwartier en laat de accu meer leveren, of minder uit het net laden, zodra het kwartier boven het doel zou eindigen. Laden uit het net blijft altijd onder het doel. Alleen in België, Vlaanderen.\"},\"peak_target_kw\":{\"label\":\"Doelpiek\",\"help\":\"Leeg: de maandpiek tot nu.\",\"more\":\"Automatisch (leeg): het hoogste van 2,5 kW en de piek van deze maand tot nu. ZEPHYR voorkomt dan alleen een nieuwe, hogere maandpiek. Een vaste doelpiek (bijv. 3,5 kW) geldt de hele maand; lager dan 2,5 kW levert niets op.\"},\"peak_reserve_kwh\":{\"label\":\"Reserve voor pieken\",\"help\":\"Leeg: 2 kWh per set.\",\"more\":\"De planner houdt deze lading vast voor pieken, bovenop de buffer. Zo is er 's avonds nog lading om een kwartier af te vlakken. Automatisch (leeg): 2 kWh per set, hoogstens 30 % van de bruikbare lading (teruggerekend op Vlaamse meetdata). 0 = geen reserve; de planner weegt een nieuwe maandpiek dan alleen in euro's af.\"},\"peak_month_entity\":{\"label\":\"Maandpiek van de meter\",\"help\":\"Optioneel: de piek van deze maand volgens de meter.\",\"more\":\"Een Belgische meter geeft de piek van deze maand (1-0:1.6.0); DSMR en HomeWizard tonen die als sensor. ZEPHYR gaat dan uit van de piek van de meter, ook na een herstart. Zonder sensor telt ZEPHYR de piek zelf.\"},\"preferred_set\":{\"label\":\"Voorkeursset\",\"help\":\"Deze set doet het werk als één set genoeg is: hij levert eerst en laadt eerst. Is hij leeg, vol of op zijn maximum, dan neemt de volgende het over. Geen = op SOC (leegste eerst laden, volste eerst leveren).\",\"more\":\"Boven het vermogen van de voorkeursset schakelt de volgende set binnen enkele seconden bij. De voorkeur gaat voor op het gemeten rendement. Een set die terugkomt na leeg, vol of kalibreren neemt het pas over met wat marge, zodat er niet steeds gewisseld wordt (elke wissel is een start). Voorbeeld: 1600 AC+ (voorkeur) en 800 Plus, 's nachts 350 W: de 1600 levert alleen, tot hij op zijn minimum zit; daarna neemt de 800 Plus het over. Overdag 900 W zon: de 1600 laadt alleen; boven 1600 W schakelt de 800 Plus binnen enkele seconden bij.\"},\"price_all_in\":{\"label\":\"Deze bron is al all-in\",\"help\":\"Aan: de prijssensor bevat al btw, energiebelasting en opslag. ZEPHYR rekent hem terug naar de marktprijs en telt niets dubbel.\",\"more\":\"Alleen voor een Nord Pool- of ENTSO-e-sensor die al btw of opslag bevat. Beter is een kale sensor (btw 0, extra kosten 0). Met deze optie rekent ZEPHYR de prijs terug met de tarieventabel van je leverancier: de inkoopprijs is dan precies de sensorprijs. Wijkt de opslag in je sensor af van die van je leverancier, dan wijkt de terugleverprijs iets af. Niet voor de sensor van je leverancier zelf (Tibber, Zonneplan …): kies die bij Tarieven.\"},\"solar_shed_entities\":{\"label\":\"Zonnepanelen in de schuur\",\"help\":\"De omvormers waarvan de panelen op de schuur liggen; de rest ligt op het dak.\",\"more\":\"Kies dit per omvormer in de lijst Zonnepanelen-vermogen: Dak of Schuur. Het huisplaatje toont het vermogen dan op de goede plek. Panelen aan de Zendure-set zelf staan altijd bij de schuur.\"},\"curtail_switch_off\":{\"label\":\"Omvormers mogen uit\",\"help\":\"Aan: kan de grootste omvormer het overschot niet meer wegregelen, dan zet ZEPHYR de kleinste omvormers één voor één uit, en weer aan als het huis van het net gaat halen. Uit: ZEPHYR begrenst alleen.\",\"more\":\"Of je 1 of 4 omvormers hebt maakt niet uit: dit is één knop voor allemaal. Minimaal 5 minuten tussen twee wissels per omvormer.\"}},\"restarting\":\"ZEPHYR start opnieuw met de nieuwe instellingen…\",\"pending\":\"{n} wijzigingen nog niet bewaard · ZEPHYR start kort opnieuw\",\"pending_one\":\"1 wijziging nog niet bewaard · ZEPHYR start kort opnieuw\",\"cancel\":\"Annuleren\",\"save_restart\":\"Opslaan en herstarten\",\"saving\":\"Bezig…\",\"saved\":\"bewaard\",\"not_saved\":\"niet bewaard\",\"reset\":\"Standaard terugzetten\",\"clear\":\"Leegmaken\",\"remove\":\"Weghalen\",\"choose_entity\":\"Kies of typ een entiteit\",\"actions\":{\"heating\":\"draait\",\"cooling\":\"draait\",\"drying\":\"draait\",\"fan\":\"draait\",\"preheating\":\"draait\",\"defrosting\":\"ontdooit\",\"idle\":\"staat stil\",\"off\":\"uit\"},\"errors\":{\"out_of_range\":\"Buiten de grenzen.\",\"off_step\":\"Past niet bij de stapgrootte.\",\"draft_refused\":\"Niet bewaard. {fields}\",\"not_a_number\":\"Geen getal.\",\"not_a_bool\":\"Ongeldige waarde.\",\"required\":\"Mag niet leeg zijn.\",\"unknown_choice\":\"Onbekende keuze.\",\"choose_one\":\"Kies minstens één.\",\"below_model_floor\":\"Lager dan dit model stabiel haalt.\",\"not_an_entity\":\"Dit soort entiteit past hier niet.\",\"entity_missing\":\"Entiteit niet gevonden.\",\"unknown_key\":\"Onbekende instelling.\",\"p1_missing\":\"Kies een P1-sensor.\",\"p1_pair_incomplete\":\"Kies zowel de afname- als de terugleversensor.\",\"p1_pair_same\":\"Afname en teruglevering moeten twee verschillende sensoren zijn.\",\"excluded_needs_counter\":\"De klimaatentiteit werkt alleen samen met de energieteller van de airco. Kies de teller of maak de klimaatentiteit leeg.\",\"failed\":\"Opslaan lukte niet. Probeer het opnieuw.\",\"range\":\"Kies een waarde van {min} tot en met {max}{unit}.\",\"entity_domain\":\"Dit veld verwacht een {domain}-entiteit\",\"wrong_country\":\"Deze leverancier hoort niet bij het gekozen land.\",\"wrong_region\":\"Dit netgebied hoort niet bij het gekozen gewest.\",\"supplier_all_in\":\"Dit is de all-in prijs van je leverancier. ZEPHYR heeft de kale marktprijs nodig (Nord Pool, ENTSO-e of EnergyZero) en rekent de prijs van je leverancier zelf uit. Kies een marktbron en bij Tarieven je leverancier.\"},\"vac_active\":\"Op vakantie\",\"vac_home\":\"Thuis\",\"vac_off\":\"De planner rekent met het gewone verbruik.\",\"vac_until\":\"Tot {until}. De planner rekent tot dan met het verbruik bij afwezigheid en laadt op tijd voor de terugkomst.\",\"vac_open\":\"Zonder einddatum; zet het uit als je terug bent.\",\"vac_auto\":\"Vanzelf aan sinds {since}: niemand is 24 uur thuis geweest (optie hieronder). Gaat uit zodra iemand thuiskomt.\",\"vac_until_label\":\"Terug op\",\"vac_start\":\"Vakantie aanzetten\",\"vac_stop\":\"Vakantie uitzetten\",\"vac_help\":\"Tijdens een vakantie rekent de planner met het sluimerverbruik en leert hij dat apart; het gewone verbruiksprofiel blijft schoon. Een einddatum is optioneel.\",\"house_note\":\"Wanneer je je apparaten meestal laat draaien. Met één tik onder Prijzen en plan kiest ZEPHYR de goedkoopste start binnen dit venster. Het venster wijzigen herlaadt ZEPHYR even.\",\"house_floor_scheme\":\"alleen bij het huisplaatje; blijft bewaard\",\"house_floor\":\"Verdieping\",\"save\":\"Opslaan\",\"discard\":\"Annuleren\",\"floors\":{\"attic\":\"Zolder\",\"first\":\"1e verdieping\",\"ground\":\"Begane grond\",\"shed\":\"Schuur\",\"outside\":\"Buiten\"},\"appl_learned\":\"geleerd uit {n} programma's\",\"appl_default\":\"standaardprofiel\",\"appl_airco\":\"niet uit de accu (Grote verbruikers)\",\"appl_from\":\"Niet vóór\",\"appl_until\":\"Klaar om\",\"appl_parts\":\"Dagdelen\",\"parts\":{\"morning\":\"Ochtend\",\"afternoon\":\"Middag\",\"evening\":\"Avond\",\"night\":\"Nacht\"},\"part_hours\":{\"morning\":\"6–12 uur\",\"afternoon\":\"12–18 uur\",\"evening\":\"18–24 uur\",\"night\":\"0–6 uur\"},\"appl_shown\":\"Tonen op Stroom\",\"appl_after\":\"Altijd na de was\",\"appl_after_help\":\"plan de droger mee (één keer, na de laatste was) als je de was plant\",\"sections\":{\"meter\":\"Meter\",\"prices\":\"Prijzen\",\"solar\":\"Zon\",\"counters\":\"Tellers\",\"plan\":\"Plan\",\"curtail\":\"Afknijpen\",\"solar_charge\":\"Laden uit zon\"},\"group_sub\":{\"battery\":\"sets, min., max., kalibratie\",\"tariffs\":\"leverancier, opslagen, vaste kosten\",\"corrections\":\"warmtepomp, airco, laadpaal, quooker\",\"vacation\":\"niemand thuis\",\"house\":\"plaatje, verdiepingen, apparaten\",\"testing\":\"live na herstart\"},\"sets_one\":\"Set\",\"sets_many\":\"Sets\",\"sets_sub\":\"naam en fase\",\"sets_unknown\":\"Fase onbekend bij {sets}: ZEPHYR rekent dan met het slechtste geval.\",\"phase_box\":\"Vermogen per fase\",\"phase_box_sub\":\"optioneel · voor de diagnose en het herkennen van de fase per set\",\"phase_import\":\"Afname\",\"phase_export\":\"Teruglevering\",\"phase_power\":\"Vermogen\",\"table_from\":\"uit de tabel\",\"table_own\":\"eigen bedrag\",\"table_source\":\"bron: {source}\",\"table_checked\":\"gecontroleerd {date}\",\"table_published\":\"gepubliceerd {value} incl. btw\",\"table_value\":\"tabel: {value}\",\"table_unpublished\":\"Niet gepubliceerd door {supplier}\",\"table_missing_export\":\"Vul je verkoopvergoeding in (contractbevestiging of jaarafrekening). Tot dan rekent ZEPHYR teruglevering met de kale marktprijs.\",\"table_missing_certificates\":\"Vul de bijdrage groene stroom en WKK in. {supplier} vermeldt die op de tariefkaart, meestal rond 1,5 ct/kWh. Tot je die invult, is je afnameprijs iets te laag.\",\"table_missing_fee\":\"{supplier} publiceert geen vaste vergoeding in de tabel: de vaste kosten per maand tellen alleen databeheer. Vul Vaste kosten per maand in.\",\"target_box\":\"Doel op het net\",\"target_box_sub\":\"Waar de accu op mikt. + = afname, − = teruglevering.\",\"target_dir\":{\"import\":\"{w} W afname\",\"export\":\"{w} W teruglevering\",\"zero\":\"0 W\"},\"target_crossed\":\"Het doel bij laden ligt boven dat bij leveren. Dat werkt, maar de accu kan vaker tussen laden en leveren wisselen.\",\"target_more\":{\"t1\":\"Standaard: leveren +5 W, laden −30 W. Dat geeft de minste afname en teruglevering.\",\"t2\":\"Sommige meters doen het niet goed als ze vaak tussen afname en teruglevering wisselen. Kies dan voor beide een positief getal (bijv. +25 W). De meter blijft dan aan de afnamekant. Dat kost wat extra afname: bij +25 W ongeveer 0,025 kWh per uur dat de accu levert of laadt.\",\"t3\":\"Doel bij laden boven 0: de accu laadt dan voor dat aantal watt uit het net.\",\"t4\":\"Per seizoen wisselen kan met een HA-automatisering op de entiteiten Doelwaarde net bij leveren en Doelwaarde net bij laden.\",\"t5\":\"Bij een negatieve terugleverprijs levert ZEPHYR nooit terug, ook niet als het doel bij leveren negatief is.\"},\"target_slow\":\"Je meter meldt elke {s} s (DSMR 4 of ouder): sommige van die meters wisselen slecht tussen afname en teruglevering.\",\"target_fast\":\"Je meter is snel genoeg; je kunt dit terugzetten naar de standaard.\",\"section_sub\":{\"solar_charge\":\"ZEPHYR laadt pas uit de zon als het overschot een tijdje groot genoeg is, en stopt pas als je een tijdje stroom afneemt. Zo schakelt de accu minder vaak aan en uit: dat spaart het relais en levert bij een klein overschot weinig op.\"},\"solar_below_min\":\"Onder het minimumvermogen ({w} W) start de accu toch pas bij het minimum.\",\"auto\":\"automatisch\",\"auto_sets\":\"Automatisch: {w} ({build}, zoals de sets melden).\",\"auto_set\":\"Automatisch: {w}, zoals de set meldt.\",\"auto_own\":\"Eigen maximum; automatisch zou {w} zijn.\",\"auto_above\":\"Hoger dan de sets toestaan; ZEPHYR gebruikt {w}.\",\"auto_fuse_1\":\"Automatisch: {a} A, de gangbare zekering bij 1 fase.\",\"auto_fuse_3\":\"Automatisch: {a} A per fase, de gangbare zekering bij 3 fasen.\",\"grid_import_tip\":\"Aanbevolen met een laadpaal of warmtepomp.\",\"fixed_note\":\"Vast of variabel contract: vul de bedragen per kWh van je tarievenblad in, inclusief btw. Energiebelasting, btw en saldering komen uit de tarieventabel; de marktprijs telt niet mee.\",\"appl_base_load\":\"Dit apparaat draait altijd; het zit al in het basisverbruik.\",\"switched_own\":\"Overgezet naar Eigen tarieven: de bedragen van {supplier} staan erin, met jouw aanpassing. Pas aan wat je wilt; Annuleren zet het terug.\",\"supplier_note_kept\":\"Met een leverancier gelden de bedragen uit de tarieventabel ({source}). Vul je zelf een bedrag in, dan ga je over naar Eigen tarieven; je eigen bedragen blijven daar bewaard.\",\"p1_on_change\":\"Je P1-sensor meldt alleen als de waarde verandert. ZEPHYR werkt daar omheen, maar een sensor die elk telegram meldt, is beter. Bij de DSMR-integratie zijn dat vaak de vermogenssensoren voor afname en teruglevering (Power consumption en Power production).\",\"auto_group_fuse\":\"Automatisch: {a} A (meer dan één set).\",\"src_loading\":\"Prijsbronnen zoeken…\",\"src_recommended\":\"Aanbevolen\",\"src_quarter\":\"per kwartier\",\"src_hour\":\"per uur\",\"src_other\":\"Andere sensor…\",\"src_hour_tip\":\"Zet de integratie op per kwartier als dat kan.\",\"src_not_bare\":\"De gekozen prijssensor is niet kaal ({label}): ZEPHYR telt opslag, belasting en btw zelf op.\",\"src_use\":\"Gebruik {name}\",\"src\":{\"bare\":\"kale prijs\",\"vat\":\"met btw\",\"markup\":\"met opslag of belasting\",\"cents\":\"in centen\",\"different\":\"wijkt af van EnergyZero\",\"unknown\":\"nog niet te controleren\",\"not_supported_yet\":\"nog niet ondersteund\",\"supplier_all_in\":\"prijs van de leverancier, all-in\",\"currency\":\"geen euro\"},\"src_change\":\"Andere bron kiezen ({n} gevonden)\",\"grid_area_region_first\":\"Kies eerst het gewest.\",\"grid_area_pick\":\"Kies je netgebied\",\"supplier_search\":\"Zoek of kies een leverancier\",\"supplier_popular\":\"Bekend\",\"supplier_all\":\"Alle leveranciers (A–Z) · {n}\",\"supplier_none\":\"Geen leverancier gevonden.\",\"contract_kind\":{\"dynamic\":\"dynamisch\",\"fixed\":\"vast\",\"variable\":\"variabel\"},\"capacity_tariff\":\"Capaciteitstarief: € {eur} per kW per jaar, minstens {min} kW.\",\"capacity_tariff_excl\":\"Capaciteitstarief: € {eur} per kW per jaar excl. btw, minstens {min} kW.\",\"supplier_unsupported\":\"Voor een vast of variabel contract in België rekent ZEPHYR nog niet. Kies een dynamische leverancier of Eigen tarieven.\",\"supplier_values_missing\":\"De tarieventabel heeft nog geen bedragen voor deze leverancier. Kies voorlopig Eigen tarieven.\",\"grid_area_needed\":\"Kies je netgebied: zonder netgebied rekent ZEPHYR geen Belgische prijzen.\",\"own_value\":\"Eigen waarde\",\"back_table\":\"terug naar de tabel ({value})\",\"back_auto\":\"terug naar automatisch ({value})\",\"back_default\":\"terug naar de standaard ({value})\",\"preferred_none\":\"Geen (op SOC)\",\"preferred_overruled\":\"Aan: dit gaat voor op de voorkeursset.\",\"src_replaced\":\"Je prijsbron was de all-in prijs van je leverancier ({from}). Die telt belasting dubbel en heeft geen prijzen vooruit; ZEPHYR gebruikt nu {to}.\",\"src_replaced_none\":\"De all-in prijs van je leverancier ({from}) is geen bron, en ZEPHYR vond geen marktprijs. Kies Nord Pool, ENTSO-e of EnergyZero; tot dan maakt ZEPHYR geen plan.\",\"src_choose_other\":\"Andere bron kiezen\",\"src_bare_how\":\"Zo maak je een kale sensor\",\"src_bare_steps\":\"Nord Pool (Marketplace): voeg de integratie nog een keer toe, of open de opties, en zet btw op 0 en extra kosten (additional costs) op {{ 0.0 }}. ENTSO-e: btw 0 en geen prijssjabloon. Kies daarna die nieuwe sensor hier.\",\"src_or_all_in\":\"Of zet hieronder Deze bron is al all-in aan: dan rekent ZEPHYR de prijs terug en telt niets dubbel.\",\"solar_where\":\"Waar liggen deze panelen?\",\"solar_where_roof\":\"Dak\",\"solar_where_shed\":\"Schuur\",\"inverters\":{\"title\":\"Zonnepanelen en omvormers\",\"how\":\"Bij een negatieve terugleverprijs regelt de grootste omvormer met een begrenzing fijn bij. Is dat niet genoeg en mogen omvormers uit, dan gaan de andere uit, de kleinste eerst. Zodra de prijs weer positief is, zet ZEPHYR alles terug.\",\"count_set\":\"{n} set\",\"count_sets\":\"{n} sets\",\"count_one\":\"1 omvormer\",\"count\":\"{n} omvormers\",\"set\":\"Zendure-set\",\"set_panels\":\"{set} (eigen panelen)\",\"set_hint\":\"ZEPHYR regelt dit zelf via de set: de panelen laden de accu en voeden het huis, niets gaat het net op. Niets in te stellen.\",\"roles\":{\"regulator\":\"regelt fijn\",\"unit\":\"gaat uit als nodig\",\"export_limit\":\"blokkeert teruglevering\",\"set\":\"levert niet terug\"},\"name\":\"Naam\",\"name_n\":\"Omvormer {n}\",\"kind\":\"Soort\",\"kinds\":{\"limit\":\"Begrenzing (%)\",\"switch\":\"Aan/uit\",\"export_limit\":\"Exportbegrenzer\"},\"entity\":\"Entiteit\",\"kind_hint\":{\"limit\":\"Getal-entiteit in %, bijv. Active power limit van SolarEdge.\",\"switch\":\"Schakelaar: aan = levert, uit = afgeknepen.\",\"export_limit\":\"Schakelaar: aan = niet terugleveren. Een eerder ingestelde schakelaar staat hier.\"},\"rated\":\"Nominaal vermogen\",\"rated_optional\":\"optioneel\",\"add\":\"Omvormer toevoegen\",\"errors\":{\"required\":\"Verplicht.\",\"not_number\":\"Kies een getal-entiteit (number.…).\",\"not_switch\":\"Kies een schakelaar (switch.…).\",\"not_found\":\"Deze entiteit bestaat niet in HA.\",\"bad_number\":\"Vul een vermogen in W in.\"}},\"appl_name\":\"Naam\",\"appl_name_hint\":\"Nog zonder eigen naam ({id}). Pas aan en sla op.\",\"appl_name_empty\":\"Geef een naam.\",\"appl_name_long\":\"Maximaal 40 tekens.\",\"appl_name_taken\":\"Deze naam is al in gebruik.\",\"appl_which\":\"Apparaten zijn programma's die ZEPHYR op het goedkoopste moment plant: vaatwasser, wasmachine, droger. Iets dat apart voorspeld wordt of niet uit de accu mag (airco, warmtepomp, laadpaal, Quooker) hoort bij Grote verbruikers. Zet een stekker bij één van de twee.\",\"appl_add\":\"Apparaat toevoegen\",\"appl_remove\":\"Verwijderen\",\"appl_remove_ask\":\"Verwijderen? De geleerde programma's gaan verloren.\"}"),
		airco: {
			blocked: "{name} {kw} · niet uit de accu",
			blocked_unknown: "Airco · niet uit de accu",
			kept_off: "({kw} nu buiten de accu)",
			allowed: "Airco {mode} · mag uit de accu",
			estimate: "schatting",
			estimate_more: "Geschat uit de energieteller van de airco (stappen van {kwh} kWh). Tussen twee stappen zakt de schatting vanzelf; stoppen ziet ZEPHYR direct aan de klimaatentiteit.",
			blocked_many: "{who} {kw} · niet uit de accu",
			blocked_many_unknown: "{who} · niet uit de accu",
			nth: "Airco {n}",
			blocked_on: "{name} aan · niet uit de accu",
			on_pending: "aan · schatting volgt",
			on: "aan",
			pending: "schatting volgt",
			pending_more: "Vermogen volgt bij de eerste stap van de energieteller (meestal binnen 15 minuten na een herstart)."
		},
		control: {
			mode: "Modus",
			live_title: "Live sturen aanzetten",
			live_text: "ZEPHYR gaat de accu echt sturen. Uitzetten kan altijd met dezelfde knop.",
			live_blocked: "Live sturen kan nu niet:",
			live_start: "Live sturen",
			cancel: "Annuleren",
			failed: "Lukte niet: {error}",
			close: "Sluiten",
			blocker: {
				no_p1: "Geen P1-sensor gekozen.",
				p1_silent: "De P1-sensor meldt niets.",
				no_sets: "Geen sets.",
				offline: "{set} is offline.",
				serial: "{set} meldt een ander serienummer.",
				fault: "{set} meldt een fout.",
				test: "Er loopt een schrijftest.",
				foreign: "{set} wordt nog door een ander systeem gestuurd. Zet dat eerst uit; live kan 5 minuten nadat het stopte.",
				elsewhere: "{set} zit ook in {integration}. Haal de set daar weg of zet die integratie uit; daarna kan live."
			}
		},
		diag: {
			title: "Diagnose",
			intro: "Voor een melding op GitHub of hulp op het forum: download de diagnose. Serienummers en IP-adressen worden weggelaten; namen van je entiteiten staan er wel in.",
			download: "Diagnose downloaden",
			export: "Kostenlogboek downloaden",
			busy: "Bezig…",
			exported: "{path} gedownload ({rows} kwartieren).",
			failed: "Lukte niet: {error}",
			counters: "Schrijfacties, laatste 24 uur",
			set: "Set",
			ram: "Vermogen",
			flash: "Flash",
			relay: "Relais (gestuurd)",
			failed_col: "Mislukt",
			counters_note: "Vermogensopdrachten gaan naar het werkgeheugen; stand-by en laadgrenzen naar het flashgeheugen (zo min mogelijk). Relais telt de wissels tussen leveren, laden en uit.",
			last_error: "Laatste fout: {error}",
			no_sets: "Geen sets.",
			events: "Gebeurtenissen",
			refresh: "Vernieuwen",
			no_events: "Nog geen gebeurtenissen sinds de laatste start.",
			kind: {
				control: "Regeling",
				mode: "Modus",
				live: "Sturen",
				airco: "Buiten de accu",
				write: "Flash",
				warning: "Let op"
			},
			event: {
				reason_code: "Reden: {code}",
				mode: "Modus: {mode}",
				live: "Live sturen aan",
				shadow: "Live sturen uit (schaduwmodus)",
				test: "Schrijftest {power} W",
				test_end: "Schrijftest klaar",
				second_controller: "Iets anders stuurt de set ook (tweede regelaar)",
				smartmode_reverted: "{set}: {count}× in een uur teruggevallen op eigen sturing",
				excluded_on: "{name} buiten de accu: {kw}",
				excluded_off: "{name} niet meer buiten de accu",
				flash: "{set}: {cause} in het flashgeheugen geschreven",
				max_limit: "{set}: {parts} W (niet door ZEPHYR)",
				max_limit_blocked: "{set}: {parts} W (geblokkeerd, niet door ZEPHYR)",
				max_charge: "max. laden {from} → {to}",
				max_deliver: "leveren {from} → {to}",
				packs: "{set}: {from} → {to} packs, {kwh_from} → {kwh_to} kWh",
				excluded_many: "{n} verbruikers"
			},
			cause: {
				standby: "stand-by",
				soc_limits: "laadgrenzen",
				test: "schrijftest",
				grid_reverse: "terugleverblokkade"
			},
			counters_shadow: "Opdrachten, laatste 24 uur (schaduw)",
			shadow_counts: "Schaduwmodus: geteld wat ZEPHYR zou sturen. Er is niets naar de set geschreven; Mislukt telt alleen echte schrijfacties.",
			profile: "Verbruiksprofiel",
			workday: "Werkdag",
			weekend: "Weekend",
			profile_source: "Geleerd verbruik per uur, waarmee de planner rekent. Bron: {source}.",
			profile_total: "Huis per dag: {kwh} kWh",
			profile_airco: "airco {kwh} kWh (niet uit de accu)",
			profile_house: "Huis (zonder airco)",
			profile_airco_legend: "Grote verbruikers",
			profile_learned: "nog niet geleerd ({n} van 24 wel): de planner rekent daar met het gemiddelde, {mean} kWh per uur",
			profile_hour: "{hour}:00 · huis {house} kWh · airco {airco} kWh · {n}× gemeten",
			profile_empty_workday: "Nog geen werkdagen geleerd. Tot dan rekent de planner elk uur met het gemiddelde ({mean} kWh).",
			profile_empty_weekend: "Nog geen weekenddagen geleerd. Tot dan rekent de planner op zaterdag en zondag elk uur met het gemiddelde ({mean} kWh).",
			check_title: "Plan tegen werkelijkheid",
			check_intro: "Wat het plan van de avond ervoor verwachtte, naast wat er gebeurde. Laatste {n} hele dagen; alleen kwartieren waarvoor een plan was.",
			check_none: "Nog geen hele dag met een plan van de dag ervoor. Dit vult zich vanaf morgen.",
			check_expected: "Verwacht",
			check_actual: "Gemeten",
			check_diff: "Verschil",
			check_daily: "Gem. per dag ernaast",
			check_per_day: "Per dag: {metric}",
			check_partial: "{n} van {of} kwartieren met een plan",
			m_load: "Verbruik huis",
			m_solar: "Zon",
			m_import: "Afname",
			m_export: "Teruglevering",
			m_cost: "Kosten",
			energy_title: "Energietellers",
			energy_sub: "ZEPHYR's eigen tellers per set (kWh sinds de start), met wat er na een gat is aangevuld",
			energy_charged: "Geladen",
			energy_discharged: "Geleverd",
			energy_solar: "Zon",
			energy_estimated: "Geschat",
			energy_failed: "Mislukte uitlezingen",
			energy_total: "Totaal",
			energy_open: "Set niet bereikbaar sinds {since}: wordt aangevuld zodra hij terug is.",
			energy_open_restart: "Herstart sinds {since}: wordt aangevuld bij het eerste rapport.",
			energy_gaps: "Laatste gaten",
			energy_no_gaps: "Geen gaten: de tellers liepen zonder onderbreking.",
			energy_m_none: "niets aan te vullen",
			energy_m_interpolate: "doorgetrokken",
			energy_m_soc: "uit de SOC",
			energy_restart: "herstart",
			energy_nothing: "0 kWh",
			energy_note: "Geschat = aangevuld na een gat (doorgetrokken bij korte gaten, anders uit het verschil in SOC). Mislukte uitlezingen tellen sinds de start van ZEPHYR.",
			peaks_title: "Korte pieken",
			peaks_line: "Korte pieken uit het net: vandaag {today} ({n}×), gemiddeld {mean} per dag",
			peaks_info: "Plotselinge stijgingen van meer dan 800 W (zoals een Quooker) volgt ZEPHYR de eerste 10 s niet. Dat scheelt schrijfacties en heen-en-weer regelen; deze energie komt uit het net.",
			peaks_bars: "Korte pieken per dag, laatste 14 dagen",
			peaks_note: "Na een herstart van HA begint deze reeks opnieuw.",
			appl_title: "Apparaatprofielen",
			appl_empty: "Nog geen apparaten. Voeg ze toe bij Apparaten en diensten → ZEPHYR → Apparaat toevoegen.",
			appl_learned: "geleerd uit {n} programma's",
			appl_default: "standaardprofiel",
			appl_per_run: "{kwh} en {time} per programma",
			appl_plug: "met stekker",
			appl_noplug: "zonder stekker",
			appl_running: "Draait nu",
			appl_chart: "Vermogen per minuut van een programma, tot {max} W",
			appl_max: "max. {w} W",
			kind_washer: "wasmachine",
			kind_dryer: "droger",
			kind_dishwasher: "vaatwasser",
			kind_other: "overig",
			sec_planner: "Planner",
			sec_measure: "Meting en set",
			sec_log: "Logboek",
			energy_gaps_all: "Toon alle {n} gaten",
			energy_gaps_less: "Toon minder",
			relay_days: "Relais per dag · {set}",
			day: "Dag",
			relay_total: "Totaal (set)",
			relay_total_tip: "wat de set zelf meldde (acStatus, anders packState)",
			cause_start: "Start",
			cause_stop: "Stop",
			cause_direction: "Richting",
			cause_standby: "Stand-by",
			cause_set: "Set zelf",
			cause_start_tip: "stil → laden of leveren",
			cause_stop_tip: "naar 0 W",
			cause_direction_tip: "laden ↔ leveren",
			cause_standby_tip: "naar stand-by",
			cause_set_tip: "wat de set zelf deed, bijv. vol",
			relay_mismatch: "Op deze dag schakelde het relais van de set {n} keer of vaker, veel meer dan ZEPHYR vroeg. Dat slijt het relais.",
			appl_base_load: "Dit apparaat draait altijd; het zit al in het basisverbruik.",
			run_start: "Begin",
			run_minutes: "Duur",
			run_peak: "Piek",
			run_counts: "Telt",
			run_counted: "telt mee",
			run_not_counted: "telt niet",
			run_reason_too_small: "te weinig energie voor een programma van dit soort apparaat",
			run_reason_no_heating: "geen verwarmingselement gezien (≥ 1 000 W)",
			run_reason_other: "geen programma van dit soort apparaat",
			runs_all: "alle {n} programma's",
			runs_less: "minder programma's",
			appl_base_w: "Basis van de stekker: {w}",
			appl_kind_more: "Meer over wat als programma telt",
			appl_kind_tip: "Vaatwasser, wasmachine en condensdroger: een programma telt alleen met een verwarmingselement en genoeg energie. Een warmtepompdroger heeft geen element nodig.",
			run_merged: "{n} samengevoegd",
			exec_all: "Toon alle {n} dagen",
			exec_title: "Uitvoering per dag",
			exec_quarters: "{n} kwartieren",
			exec_missed: "{n} niet uitgevoerd",
			exec_min: "{n} min",
			exec_twin: "tegen de schaduw",
			exec_twin_tip: "Vergeleken met wat ZEPHYR gedaan zou hebben (schaduw).",
			exec_why: {
				full: "vol",
				empty: "leeg",
				idle_small: "kleine vraag",
				switching: "schakelen",
				standby_mode: "stand-by",
				no_set: "geen set",
				blocked: "geblokkeerd",
				temperature: "temperatuur",
				calibrating: "kalibratie",
				p1_lost: "geen P1",
				p1_stale: "P1-meting verouderd",
				p1_missing: "geen P1",
				p1_too_slow: "P1 te traag",
				p1_probe: "P1-test",
				p1_hold_fixed: "P1 stil: vast",
				plan_charge_wait: "wacht",
				delivering: "leveren",
				charging_solar: "zon laden",
				charging_solar_skipped: "zon te weinig",
				not_expensive: "niet duur",
				no_prices: "geen prijzen",
				recharge_min: "bijladen",
				fast_charge: "snel laden",
				fast_discharge: "snel ontladen",
				plan_hold: "vasthouden",
				plan_charge: "laden",
				plan_export: "terugleveren",
				pulsing_load: "pulserende last",
				keep_awake: "wakker houden",
				peak_shaving: "kwartierpiek",
				peak_exceeded: "piek overschreden",
				plan_hold_export: "vasthouden",
				reserve_charge: "reserve"
			},
			exec_changed: "Plan bijgesteld: {n} kwartieren anders dan het dagplan",
			changed_by: "door {why}",
			changed_why: {
				settings: "instelling",
				prices: "nieuwe prijzen",
				forecast: "zonneverwachting",
				start: "herstart",
				replan: "herberekening"
			},
			cons_title: "Grote verbruikers: verwacht en gemeten",
			cons_intro: "Verbruikers op buitentemperatuur: wat ZEPHYR voor de dag verwachtte tegen wat de tellers maten.",
			cons_days: "{n} dagen",
			cons_per_day: "Per dag",
			cons_row: "verwacht {exp}, gemeten {act}",
			cons_dd: "{n} graaddagen"
		},
		savings: {
			title: "Besparing door de accu",
			period: "Periode",
			p_today: "Vandaag",
			p_week: "Deze week",
			p_month: "Deze maand",
			p_year: "Dit jaar",
			saved: "bespaard",
			lost: "verloren",
			without: "Zonder accu",
			no_data: "Nog geen gegevens voor deze periode.",
			incomplete: "{n} van {total} kwartieren zonder gegevens; de bedragen zijn dan te laag.",
			solar_partial: "Zon over {n} van {total} kwartieren.",
			days_title: "Per dag, laatste 30 dagen",
			days_total: "Samen {amount} over {n} dagen.",
			unknown: "onbekend",
			day_incomplete: "onvolledig",
			leg_win: "Bespaard",
			leg_loss: "Verloren",
			leg_part: "Dag onvolledig",
			split_title: "Waar het vandaan komt, {period}",
			solar_part: "Zon bewaard",
			solar_part_help: "Zon die overdag in de accu ging en 's avonds of 's nachts het huis voedde, in plaats van terug te leveren tegen een lagere prijs.",
			trade_part: "Prijsverschil",
			trade_part_help: "Uit het net laden als stroom goedkoop is en leveren als die duur is. Na verlies; kan negatief zijn als het verschil te klein was.",
			charged: "geladen",
			delivered: "geleverd",
			per_kwh: "bespaard per geleverde kWh",
			notes_title: "Wat telt mee",
			note_compare: "Vergelijking: hetzelfde huis en dezelfde zon, één keer met en één keer zonder accu, met je eigen tarieven per kwartier.",
			note_fixed: "Vaste kosten (vastrecht, netbeheer) zijn met en zonder accu gelijk en tellen niet mee.",
			note_saldering: "Saldering loopt tot {date}; tot dan is teruglevering bijna evenveel waard als afname, en levert zon vasthouden minder op.",
			note_since: "Het kostenlogboek loopt sinds {date}; daarvoor is er niets bekend.",
			ps_today: "Vandaag",
			ps_week: "Week",
			ps_month: "Maand",
			ps_year: "Jaar",
			note_hourly: "Dagen vóór {date} zijn achteraf teruggerekend uit de uurstatistiek van HA, met dezelfde rekenwijze maar per uur in plaats van per kwartier: iets minder precies.",
			day_hourly: "teruggerekend per uur",
			leg_hourly: "Teruggerekend per uur",
			optional: "optioneel",
			choose_entity: "Kies of typ een entiteit",
			bf_title: "Eerdere dagen terugrekenen",
			bf_intro: "Het kostenlogboek meet sinds {date}. Voor de dagen daarvoor rekent ZEPHYR de besparing terug uit de uurstatistiek van Home Assistant: je P1-tellers (uit Instellingen), de laad- en leverteller van de accu, zon en prijs.",
			bf_first: "Vanaf",
			bf_charge: "Accu geladen (energieteller, kWh)",
			bf_discharge: "Accu geleverd (energieteller, kWh)",
			bf_solar: "Zon (energieteller)",
			bf_price: "Prijs",
			bf_help: "Kies de tellers van de set uit de periode vóór ZEPHYR, bijvoorbeeld die van de vorige integratie. Uren zonder tellerstand tellen niet mee; uren zonder prijs krijgen geen bedrag. Nog een keer terugrekenen vervangt de vorige keer.",
			bf_run: "Terugrekenen",
			bf_busy: "Bezig…",
			bf_clear: "Teruggerekende dagen weghalen ({n})",
			bf_done: "{n} dagen teruggerekend ({first} – {last}). {skipped} uur zonder tellerstand, {unpriced} uur zonder prijs.",
			bf_nothing: "Geen dagen om terug te rekenen in deze periode.",
			bf_removed: "{n} teruggerekende dagen weggehaald.",
			bf_err_no_counters: "Kies eerst de P1-tellers voor afname en teruglevering in Instellingen → Bronnen.",
			bf_err_no_battery_counters: "Kies de laad- en leverteller van de accu.",
			bf_err_entity_missing: "Niet gevonden: {entities}.",
			bf_err_bad_date: "Ongeldige datum.",
			bf_err_no_connection: "Geen verbinding met Home Assistant.",
			bf_price_ez: "EnergyZero (marktprijs NL per uur, wordt opgehaald)",
			bf_price_sensor: "Een sensor met statistiek in HA",
			bf_price_pick: "Prijssensor",
			bf_ez_failed: "EnergyZero gaf voor {n} dag(en) geen prijzen; probeer het later nog eens.",
			title_solar: "Besparing door zon en accu",
			without_both: "Zonder zon en accu",
			sun_group: "Zon",
			sun_direct: "Zon direct gebruikt",
			sun_direct_help: "zon die het huis meteen gebruikte, in plaats van stroom te kopen.",
			sun_export: "Zon teruggeleverd",
			sun_export_help: "Zon die naar het net ging; tot 2027 bijna evenveel waard als afname, plus 10 % bonus overdag.",
			sun_bonus: "Waarvan zonnebonus {euro}.",
			sun_after_saldering: "Vanaf 1-1-2027 levert teruglevering alleen marktprijs + opslag + bonus op.",
			battery_group: "Accu",
			sun_total: "zon",
			self_consumption: "zelf gebruikt",
			note_solar: "Zon = wat je zonder zonnepanelen méér had betaald: direct verbruik tegen de inkoopprijs en teruglevering tegen de terugleverprijs.",
			battery_only: "Alleen accu",
			day_split: "zon {sun}, accu {bat}",
			day_estimated: "deels geschat",
			leg_sun: "Zon",
			leg_estimated: "Deels geschat",
			bf_soc: "Laadtoestand accu (%)",
			bf_warn_pv: "Let op: deze tellers zijn van een andere Zendure-integratie en bevatten de zonnepanelen op de set; in de zomer telt die zon dan als accu.",
			cost_today: "Kosten vandaag",
			cost_week: "Kosten deze week",
			cost_month: "Kosten deze maand",
			cost_year: "Kosten dit jaar",
			p_yesterday: "Gisteren",
			ps_yesterday: "Gist.",
			no_yesterday: "Nog geen volledige dag",
			yesterday_short: "Gisteren heeft maar {n} kwartieren in het logboek (bijvoorbeeld omdat HA uit stond); de bedragen zijn dan te laag.",
			cost_yesterday: "Kosten gisteren"
		},
		flow: {
			title: "Nu",
			solar: "Zon",
			house: "Huis",
			airco: "waarvan airco {w}",
			none: "geen",
			balanced: "op nul",
			shadow_chip: "Schaduw",
			s_idle: "Er loopt nu bijna geen stroom.",
			s_solar_house: "zon {w} naar het huis",
			s_solar_battery: "zon {w} naar de accu",
			s_export: "{w} teruglevering",
			s_grid_house: "net {w} naar het huis",
			s_grid_battery: "net {w} naar de accu",
			s_battery_house: "accu {w} naar het huis",
			grid: "Net",
			grid_in: "Afname",
			grid_out: "Teruglevering",
			charging: "Accu laadt",
			delivering: "Accu levert",
			battery: "Accu",
			estimated: "geschat",
			curtailed: "Afgeknepen tot {pct} %",
			inverter_off: "Omvormer uit",
			export_blocked: "Teruglevering geblokkeerd"
		},
		stroom: {
			zero_title: "Nul op de meter vandaag",
			zero_sub: "Tijd dat de meter binnen ±{band} W van zijn doel bleef, zolang ZEPHYR stuurde",
			zero_empty: "ZEPHYR heeft vandaag nog niet op nul gestuurd.",
			zero_shadow: "ZEPHYR stuurt niet (schaduw): er is geen score.",
			zero_good: "goed · doel {goal}",
			zero_low: "onder het doel van {goal}",
			zero_in: "binnen ±{band} W",
			zero_import: "afname",
			zero_export: "teruglevering",
			zero_idle: "niet op nul (laden, vasthouden, schaduw)",
			zero_strip: "Per 5 minuten: binnen de band, afname, teruglevering of niet op nul",
			zero_imported: "Afgenomen tijdens sturen",
			zero_exported: "Teruggeleverd tijdens sturen",
			zero_mean: "Gem. afwijking",
			routes_title: "Energie per route vandaag",
			routes_sub: "Waar de stroom vandaan kwam en heen ging, 00:00–{until} (per kwartier geschat)",
			routes_none: "Nog geen afgesloten kwartier vandaag.",
			src_solar: "Zon",
			src_grid: "Net",
			src_battery: "Accu",
			to_house: "huis",
			to_battery: "accu",
			to_grid: "net",
			self_use: "Zelf gebruikt van de zon",
			own_source: "Huis uit eigen bron",
			grid_battery_price: "Net → accu, gem. prijs",
			airco_title: "Airco vandaag",
			airco_sub: "Telt mee in het huis, maar de accu voedt hem niet",
			airco_share: "{share} van het huisverbruik",
			airco_fed: "Gevoed door",
			airco_cost: "Airco-stroom van het net",
			airco_price: "Gem. prijs",
			reg_title: "Regeling · laatste 10 minuten",
			reg_sub: "Of ZEPHYR snel genoeg bijstuurt en de accu doet wat gevraagd wordt",
			reg_empty: "Nog geen metingen sinds de start.",
			reg_p1: "P1 t.o.v. doel (afname +)",
			reg_battery: "Accu (+ laden, − leveren)",
			reg_ago: "−{m} min",
			reg_now: "nu",
			reg_dev: "P1 t.o.v. doel",
			reg_sp: "gevraagd aan accu",
			reg_bat: "accu werkelijk",
			reg_idle: "niet op nul",
			reg_shadow: "schaduw: ZEPHYR stuurt niet",
			reg_recovery: "Hersteltijd na een piek (mediaan)",
			reg_seconds: "{s} s",
			reg_follow: "Accu volgt opdracht, gem. verschil",
			reg_peaks: "Pieken > 150 W",
			devices_title: "Verbruikers vandaag",
			devices_sub: "Per apparaat met een eigen stekker of meter (kWh, 00:00–nu)",
			rest: "Overig huis",
			airco_not_battery: "Niet uit de accu",
			airco_fed_line: "zon {solar} · net {grid}",
			house_total: "Huis totaal",
			devices_hint: "Voeg apparaten met een slimme stekker toe via Apparaten en diensten → ZEPHYR → Apparaat toevoegen.",
			kind_airco: "Airco",
			kind_washer: "Wasmachine",
			kind_dishwasher: "Vaatwasser",
			kind_dryer_heat_pump: "Droger",
			kind_dryer_condenser: "Droger",
			kind_other: "Apparaat",
			devices_all: "Toon alle {n} verbruikers",
			devices_less: "Minder tonen",
			airco_not_battery_many: "Niet uit de accu",
			incomplete: "onvolledig",
			incomplete_tip: "Vandaag heeft kwartieren van vóór de meting van het airco-verbruik; dit getal is te laag.",
			airco_blocked_at: "geblokkeerd bij: {modes}",
			idle_small: "Stil door kleine vraag (24 u)",
			idle_small_v: "{d}, {kwh} van het net, {n}×",
			hm: "{h} u {m} min",
			min: "{n} min",
			one_meter: "één meter",
			unit_heating: "{name} verwarmt",
			unit_cooling: "{name} koelt",
			unit_on: "{name} aan",
			unit_idle: "{name} rust",
			unit_off: "{name} uit",
			kind_heat_pump: "Warmtepomp",
			outdoor_note: "vermogen gemeten op de buitenunit, samen met {names}",
			kind_ev: "Laadpaal",
			kind_quooker: "Quooker",
			rename: "Naam wijzigen",
			give_name: "Geef een naam"
		},
		appl: {
			title: "Apparaten plannen",
			running: "Draait nu",
			today: "vandaag",
			tomorrow: "morgen",
			calculating: "beste start wordt berekend…",
			tap: "Tik om te plannen",
			per_run: "~{euro} per keer",
			start: "start",
			and: "en",
			after_wash: "na de was",
			cheaper: "{euro} goedkoper dan nu",
			tap_plan: "Plannen",
			tap_more: "Nog een keer plannen",
			tap_clear: "Niet meer plannen"
		},
		house: {
			title: "Nu",
			sub: "Stroom in huis en omgeving",
			roof: "Zonnepanelen (dak)",
			shed_solar: "Zonnepanelen (schuur)",
			battery: "Accu",
			charging: "Laden",
			delivering: "Leveren",
			idle: "Rust",
			ev: "Laadpaal",
			grid: "Net",
			import: "Afname",
			export: "Teruglevering",
			rest: "Overig",
			sun: "Zon",
			production: "(productie)",
			charging_l: "(laden)",
			delivering_l: "(leveren)",
			idle_l: "(rust)",
			consumers: "Verbruikers",
			house: "(huis)",
			ev_sub: "(elektrische auto)",
			import_l: "(afname)",
			export_t: "Net → op nul",
			export_l: "(teruglevering)",
			home: "Huis",
			total: "Totaal",
			rest_of: "waarvan overig",
			to_battery: "→ accu",
			to_house: "→ huis",
			to_grid: "→ net",
			src_sun: "Zon",
			src_batt: "Accu",
			src_grid: "Net",
			dst_house: "huis",
			dst_battery: "accu",
			dst_grid: "net",
			shed_short: "Schuur",
			roof_short: "Dak",
			import_t: "Afname",
			export_t2: "Teruglevering",
			grid_zero: "Op nul",
			roof_box: "Zonnepanelen dak",
			shed_box: "Zonnepanelen schuur",
			not_from_battery: "niet uit de accu",
			shared_meter: "gedeelde meter",
			shared_with: "samen met {name}",
			measured_shadow: "Schaduwmodus: gemeten, wat er nu echt gebeurt. Plan → Nu toont wat ZEPHYR zou doen."
		},
		picture: {
			title: "Plaatje op Stroom",
			default: "Standaard huis",
			own: "Eigen afbeelding",
			note: "Je afbeelding blijft in je eigen Home Assistant. JPG, PNG of WebP; ZEPHYR verkleint hem vóór het uploaden.",
			pick: "Kies een onderdeel en tik op het plaatje: eerst waar het vak komt, dan waar de lijn aansluit.",
			step_box: "Tik waar het vak van {item} komt.",
			step_point: "Tik waar de lijn van {item} aansluit.",
			hide: "Verberg",
			show: "Toon",
			reset: "Opnieuw plaatsen",
			replace: "Andere afbeelding",
			delete: "Afbeelding verwijderen",
			uploading: "Uploaden…",
			error: "Uploaden mislukt: {msg}",
			unplaced: "Nog niet geplaatst",
			hidden: "Verborgen",
			default_sub: "3 verdiepingen",
			alt: "Alternatief huis",
			alt_sub: "2 verdiepingen",
			old: "Oud huis",
			old_sub: "het plaatje tot nu toe",
			own_sub: "uploaden en plaatsen",
			schema: "Schema",
			schema_sub: "zonder plaatje",
			schema_note: "Bij het schema staan zon, net, accu en laadpaal om het huis, zonder plaatje. De verdieping per verbruiker blijft bewaard voor als je weer een huis kiest.",
			alt_note: "Bij het alternatieve huis staat wat op Zolder staat op de 1e verdieping; de keuze per verbruiker blijft bewaard."
		},
		version: {
			update: "Update {latest}",
			busy: "Bezig met bijwerken…",
			update_title: "ZEPHYR bijwerken naar {latest}?",
			update_text: "Nu: {running}. Marketplace installeert de nieuwe versie. Daarna moet Home Assistant opnieuw starten; tot dan draait {running} door.",
			update_do: "Bijwerken",
			notes: "Wat is er nieuw",
			update_other: "v{running} · update {latest}",
			restart: "Herstart nodig",
			restart_title: "Home Assistant herstarten?",
			restart_text: "Versie {installed} is geïnstalleerd, maar {running} draait nog. Na een herstart van Home Assistant draait {installed}.",
			restart_do: "Herstarten",
			restart_other: "v{running} · herstart nodig"
		},
		selfuse: {
			title: "Meting eigenverbruik",
			intro: "Meet hoeveel de set zelf verbruikt in stand-by en wakker op 0 W. Duurt ongeveer 2 uur. Doe het 's avonds, zonder zon, met de accu tussen 30 en 80 %.",
			blocked: {
				mode: "Zet de modus op Stand-by.",
				busy: "Er loopt al een meting of test.",
				no_sets: "Geen set bereikbaar.",
				other: "Kan nu niet starten."
			},
			to_standby: "Modus op Stand-by",
			per_phase: "Duur per fase",
			min: "{n} min",
			hm: "{h} u {m} min",
			total: "Totaal ongeveer {d}.",
			start: "Meting starten",
			again: "Opnieuw meten",
			phase_n: "Fase {n} van 2",
			phase: {
				standby: "Stand-by",
				awake: "Wakker op 0 W"
			},
			left: "Nog {phase} in deze fase · totaal nog {total}",
			started: "Gestart om {time}. Ververst elke 15 s.",
			set: "{n} · {when}",
			standby: "Stand-by: {w}",
			awake: "Wakker op 0 W: {w}",
			extra_pre: "Wakker kost",
			extra: "{w} extra",
			per_day: "(≈ {kwh} kWh per dag)",
			packs: "Uit de accu gemeten: {s} / {a}.",
			diverge: "De twee metingen lopen uiteen; meet nog eens.",
			attempt: "Laatste poging gestopt: {reason} ({when}).",
			attempt_kept: "Het resultaat hierboven blijft staan.",
			stop_btn: "Stoppen",
			stop: {
				live: "live sturen aan",
				mode: "modus gewijzigd",
				solar: "zon",
				offline: "set offline",
				user: "gestopt",
				restart: "herstart",
				other: "onbekende reden"
			},
			used: "Gebruikt in het plan: {w}",
			how_measured: "gemeten",
			how_anchors: "geschat tussen volle accu's, {n} periodes",
			how_days: "geschat uit {n} hele dagen",
			used_none: "Nog geen schatting: er zijn minstens 3 periodes tussen volle accu's of 3 hele dagen nodig.",
			show_periods: "Periodes",
			show_days: "Dagen",
			period_row: "{h} u · {w} W",
			period_full: "tussen volle accu's",
			period_empty: "tussen lege accu's",
			day_row: "{kwh} kWh in {h} u",
			recalibrated: "na kalibratie",
			no_data: "De meting gaf alleen nullen; de set meldt zijn eigen verbruik niet. ZEPHYR schat het uit de energiebalans.",
			how_both: "geschat uit {p} periodes ({a} W) en {d} dagen ({dw} W)",
			not_counted: "telt niet",
			not_counted_first_day: "telt niet: eerste dag",
			not_counted_outlier: "telt niet: uitschieter"
		},
		aircos: {
			title: "Grote verbruikers",
			title_many: "Grote verbruikers",
			sub: "Grote verbruikers met een eigen teller rekent ZEPHYR los van het huisprofiel. Wat niet uit de accu mag, voedt ZEPHYR uit zon of net; ZEPHYR stuurt de verbruikers zelf niet aan.",
			name: "Naam",
			energy_entity: "Energieteller (kWh)",
			power_entity: "Vermogen (W) of stroom (A)",
			voltage_entity: "Spanning (V)",
			climate_entity: "Klimaat-entiteit",
			remove: "verwijderen",
			add: "Airco toevoegen",
			pending: "Airco's gewijzigd, nog niet opgeslagen",
			kind_power: "Vermogen (W) gemeten.",
			kind_current: "Vermogen = stroom × spanning × arbeidsfactor {pf} (geleerd uit de teller). Leeg = 230 V.",
			kind_current_new: "Vermogen = stroom × spanning × arbeidsfactor 0,95 (wordt geleerd uit de teller). Leeg = 230 V.",
			kind_none: "Leeg: vermogen geschat uit de teller.",
			measures_more: "Deze meter ziet meer dan de teller; meet hij ook ander verbruik?",
			floor_there: "De verdieping van een airco kies je bij Grote verbruikers.",
			errors: {
				required: "Kies een energieteller.",
				bad_unit: "Geen W, kW, A of mA: kies een vermogen- of stroomsensor.",
				not_found: "Entiteit niet gevonden.",
				not_climate: "Kies een climate-entiteit.",
				entity_missing: "Entiteit niet gevonden.",
				entity_domain: "Verkeerd soort entiteit.",
				heating_limit: "Tussen {min} en {max} °C.",
				not_weather: "Kies een weer-entiteit.",
				cooling_limit: "Tussen {min} en {max} °C."
			},
			temperature: "Op buitentemperatuur",
			temperature_hint: "Leert het verbruik tegen de buitentemperatuur, om het te kunnen voorspellen.",
			heating_limit: "Stookgrens",
			heating_limit_hint: "Boven deze buitentemperatuur wordt niet meer gestookt (10–22 °C).",
			outdoor_entity: "Buitentemperatuur",
			learn_after_save: "ZEPHYR leert na het opslaan, elke nacht uit de teller en de buitentemperatuur. Na 10 koude dagen is er een voorspelling.",
			learned: "Geleerd: {a} kWh per graaddag, sluimer {w} W",
			learned_days: "uit {n} koude dagen",
			learning: "Leert nog: {n} van {of} koude dagen.",
			learning_spread: "Leert nog: te weinig verschil in buitentemperatuur ({n} koude dagen).",
			learning_no_slope: "Geen verband met de buitentemperatuur gevonden; het verbruik blijft in het huisprofiel.",
			yesterday: "Gisteren {exp} kWh verwacht, {meas} kWh gemeten",
			today: "vandaag verwacht {kwh} kWh",
			not_in_plan_yet: "Tot dan rekent het plan met het gewone huisprofiel.",
			weather: "Weerverwachting",
			weather_auto: "Automatisch ({name})",
			weather_hint: "Voor de verwachte buitentemperatuur, en zonder eigen sensor ook voor het leren.",
			yesterday_measured: "Gisteren {meas} kWh gemeten",
			outdoor_hint: "Leeg: de temperatuur uit de weerverwachting.",
			kind: "Soort",
			kinds: {
				airco: "Airco",
				heat_pump: "Warmtepomp",
				other: "Anders",
				ev: "Laadpaal",
				quooker: "Quooker"
			},
			kinds_head: {
				heat_pump: "Warmtepompen",
				airco: "Airco's",
				other: "Overige",
				ev: "Laadpalen",
				quooker: "Quookers"
			},
			not_from_battery: "Niet uit de accu",
			nfb_on_airco: "Zonder klimaatentiteit ziet ZEPHYR de stand niet: altijd buiten de accu. Kies een klimaatentiteit om per stand te kiezen.",
			nfb_on: "Nooit uit de accu; zon of net vult aan.",
			nfb_off: "Mag uit de accu; ZEPHYR voorspelt het verbruik alleen apart.",
			extra_counter: "Teller {n} (kWh)",
			add_counter: "teller toevoegen",
			add_consumer: "Verbruiker toevoegen",
			in_plan: "Het plan rekent hiermee: meer verbruik op een koude dag, minder op een zachte.",
			shared_ok: "Deelt de meter met {names}. ZEPHYR telt deze meter één keer, en kijkt per airco naar de eigen klimaatentiteit.",
			shared_differs: "Zelfde vermogensmeter als {names}, maar een andere energieteller. Kies bij allebei dezelfde teller, anders telt ZEPHYR het verbruik dubbel.",
			shared_take: "Teller van {name} gebruiken",
			modes_label: "Niet uit de accu bij",
			modes_on: "In deze standen nooit uit de accu; zon of net vult aan. In de andere standen mag hij uit de accu.",
			modes_none: "Geen stand gekozen: mag altijd uit de accu. ZEPHYR telt en voorspelt hem wel.",
			estimate_note: "Zonder vermogens- of stroommeter schat ZEPHYR het vermogen uit de teller.",
			outdoor_ok: "Meldt dezelfde stroom als {names} (buitenunit). ZEPHYR telt die één keer; de kWh blijven per unit.",
			nfb_on_ev: "Laadt de auto, dan levert de accu niet mee; zon of net vult aan.",
			kind_text_other: "Verbruiker",
			n_consumers: "{n} verbruikers",
			kind_sub_quooker: "Kokendwaterkraan: korte stoten van ±1.600–2.200 W om het water heet te houden.",
			cooling_limit: "Koelgrens",
			cooling_limit_hint: "Boven deze buitentemperatuur gaat hij koelen (18–28 °C).",
			mode_heat: "Verwarmen",
			mode_cool: "Koelen",
			learned_heat: "{a} kWh per graaddag, sluimer {w} W",
			learned_cool: "{a} kWh per koelgraaddag, sluimer {w} W",
			learned_days_heat: "uit {n} koude dagen",
			learned_days_cool: "uit {n} warme dagen",
			learning_heat: "nog niet geleerd ({n} van {of} koude dagen)",
			learning_cool: "nog niet geleerd ({n} van {of} warme dagen)",
			learning_spread_mode: "nog niet geleerd: te weinig verschil in buitentemperatuur ({n} dagen)",
			season: {
				winter: "winter",
				spring: "voorjaar",
				summer: "zomer",
				autumn: "najaar"
			}
		},
		bill: {
			title: "Energierekening · {period}",
			sub_month: "Wat je stroomrekening deze maand ongeveer wordt: wat al gebruikt is, een schatting voor de rest van de maand en de vaste kosten.",
			sub_year: "Alleen wat ZEPHYR gemeten of teruggerekend heeft: vanaf {date}.",
			period: "Periode van de rekening",
			month: "Maand",
			year: "Jaar",
			expected: "verwachting {month}",
			expected_cap: "Verwachting {month}",
			follows: "verwachting volgt na de eerste 3 dagen van de maand",
			ask_fixed: "Vul je vaste kosten per maand in om de verwachte rekening te zien (vastrecht en netbeheer min de vermindering energiebelasting; staat op je jaarafrekening of in je contract).",
			to_tariffs: "Naar Instellingen → Tarieven",
			leg_sofar: "tot nu {v}",
			leg_rest: "rest van de maand {v}",
			leg_fixed: "vaste kosten {v}",
			sofar_rest: "Stroom deze maand tot nu {sofar} · rest van de maand {rest}",
			without_battery: "Zonder accu",
			without_both: "zonder accu en zon",
			worth: "De accu scheelt deze maand naar verwachting",
			worth_neg: "Zonder accu was deze maand naar verwachting goedkoper, met",
			ask_advance: "Vul je termijnbedrag in om de rekening met je voorschot te vergelijken.",
			advance_lower: "Termijnbedrag {advance} per maand → deze maand naar verwachting {diff} lager.",
			advance_higher: "Termijnbedrag {advance} per maand → deze maand naar verwachting {diff} hoger.",
			advance_only: "Termijnbedrag {advance} per maand; de vergelijking volgt met de verwachting.",
			row_sofar: "Stroom tot nu",
			row_sofar_sub: "{from} – {to}, afname − teruglevering, incl. btw",
			row_sofar_today: "vandaag, afname − teruglevering, incl. btw",
			row_rest: "Rest van de maand",
			row_rest_sub: "nog {n} dagen × gem. {mean} per dag (laatste {days} dagen)",
			row_rest_none: "nog geen volledige dag om op te schatten",
			row_fixed: "Vaste kosten",
			row_fixed_sub: "vastrecht en netbeheer − vermindering energiebelasting",
			row_capacity: "Capaciteitstarief",
			row_capacity_sub: "gemiddelde maandpiek {kw} kW, incl. btw",
			row_fixed_year: "uit het logboek, per dag",
			not_filled: "niet ingevuld",
			row_kwh: "Afgenomen / teruggeleverd tot nu",
			row_kwh_sub: "van het net",
			year_incl: "tot nu, incl. vaste kosten",
			no_year_expect: "Geen jaarverwachting: per seizoen verschilt het verbruik te veel om uit een paar maanden een jaar te schatten. Saldering zit al in de prijzen per kwartier.",
			row_energy: "Stroom",
			total: "Totaal"
		},
		sp: {
			title: "Klein vermogen",
			intro: "ZEPHYR test in ongeveer 10 minuten of je set kleine vermogens haalt (150 W tot 30 W leveren, 100 en 50 W laden). Zet eerst je andere regelaar uit. Er gaat even stroom uit en in de accu; de kosten zijn verwaarloosbaar.",
			start: "Meting starten",
			again: "Opnieuw meten",
			cost: "± 10 min · 1 schrijfactie naar het flashgeheugen",
			stop: "Stop",
			step: "Stap {n} van {of}",
			live: "Gevraagd {asked}, gehaald {got}",
			pause: "Even op 0 W tussen twee stappen…",
			deliver_w: "{w} W leveren",
			charge_w: "{w} W laden",
			refused: "De meting kan nu niet starten:",
			why: {
				live: "Meten kan alleen in de schaduwmodus. Zet ZEPHYR op Schaduw, start de meting (± 10 min) en zet hem daarna terug op Actief.",
				set_error: "De set meldt een fout.",
				soc: "Accu moet tussen 30 en 80 % staan (nu {v} %).",
				solar: "Er komt zon binnen op de set; meet na zonsondergang.",
				low_use: "Het verbruik is te laag ({v} W); er zou teruggeleverd worden. Probeer het als er meer aan staat.",
				p1: "De P1-meter meldt niet.",
				foreign: "Er stuurt nog iets anders de set aan. Zet dat eerst uit (Zendure-app/HEMS of een automatisering).",
				busy: "Er loopt al een test.",
				flash: "Te veel schrijfacties naar het flashgeheugen het afgelopen uur; probeer later.",
				no_sets: "Er is geen set online.",
				offline: "Een set is offline.",
				fault: "De set meldt een fout."
			},
			last: "Laatste meting · {when}",
			done: "klaar",
			aborted: {
				foreign: "afgebroken: andere regelaar",
				p1: "afgebroken: P1 meldde niet",
				jump: "afgebroken: verbruik sprong",
				soc: "afgebroken: accu te vol of te leeg",
				set_error: "afgebroken: fout van de set",
				restart: "afgebroken: herstart",
				stop: "gestopt",
				offline: "afgebroken: set offline",
				error: "afgebroken: fout"
			},
			col_asked: "Gevraagd",
			col_got: "Gehaald",
			col_ok: "Stabiel",
			col_eff: "Rendement",
			yes: "ja",
			no: "nee",
			proposal: "Voorstel:",
			prop_deliver: "leveren vanaf {w} W",
			prop_deliver_none: "leveren: geen lage stap gehaald",
			prop_charge: "laden vanaf {w} W",
			prop_charge_none: "laden: geen lage stap gehaald",
			no_proposal: "Geen voorstel: geen enkele lage stap was stabiel genoeg.",
			passive: "Tijdens normaal gebruik",
			passive_intro: "Telkens als er een kleine limiet staat (ook van een andere regelaar), telt ZEPHYR of de set die haalt. Laatste 30 dagen.",
			dir: {
				deliver: "Leveren",
				charge: "Laden"
			},
			band_cell: "{n}× · {pct} % gehaald",
			col_band: "Band",
			left_step: "nog {t}",
			left_total: "totaal nog {t}",
			pause_short: "pauze op 0 W"
		},
		card: {
			now: "Nu",
			tomorrow_at: "na 13:00",
			not_loaded: "ZEPHYR is niet geladen.",
			sets_title: "Accu",
			sets_sub: "{sets} sets · {packs} accu's · {kwh} kWh",
			delivering: "leveren",
			charging: "laden",
			idle: "stil",
			cycles: "Cycli",
			cycles_n: "{n} cycli",
			offline: "Offline",
			pack: "Accu {n}",
			name_prices: "ZEPHYR prijzen en plan",
			desc_prices: "Prijzen, plan en accu-lading, zoals in het ZEPHYR-paneel.",
			name_sets: "ZEPHYR sets",
			desc_sets: "Vermogen, lading per accu en cycli per set.",
			opt: {
				title: "Titel (leeg = standaard)",
				period: "Periode",
				lane: "Strook met acties",
				height: "Hoogte van de grafiek",
				packs: "Accu's per set",
				buttons: "Knoppen vandaag/morgen/48 uur"
			},
			prices_short: "Prijzen",
			now_short: "nu",
			today_short: "vandaag",
			tomorrow_short: "morgen",
			sets_sub_1: "1 set · {packs} accu's · {kwh} kWh",
			state_del: "Leveren",
			state_chg: "Laden",
			state_idle: "Stil"
		},
		fq: {
			title: "Prijsvoorspelling",
			ahead: "Dagen vooruit",
			day: "Dag {n}",
			sub: "Per bron, dag {n} vooruit, over de laatste 14 dagen. Groen = beter.",
			rank_corr: "Volgorde (rangcorrelatie)",
			cheap_hit: "8 goedkoopste kwartieren geraakt",
			dear_hit: "8 duurste kwartieren geraakt",
			level_bias: "Niveau (gemiddelde afwijking)",
			mean_error: "Gemiddelde fout",
			mean_error_anchored: "Fout na bijstellen",
			band: "Binnen de band (ruw → geijkt)",
			choice: "Keuze:",
			advice: "{name} is beter ({why}). ZEPHYR wisselt niet zelf.",
			no_advice: "nog geen advies, {n} van de {of} dagen met beide bronnen.",
			anchor_hint: "Is de fout na bijstellen voor dag 1 en 2 lager, zet dan in Instellingen → Bronnen het bijstellen aan.",
			offset: "{name} ligt elk kwartier ± {amount} {dir}: lijkt op {part}. Er staat een melding in Home Assistant.",
			too_high: "te hoog",
			too_low: "te laag",
			part: {
				energy_tax_incl_vat: "de energiebelasting incl. btw",
				energy_tax: "de energiebelasting",
				vat_on_market: "de btw over de marktprijs"
			},
			why: {
				suspect_offset: "de ander heeft een vaste afwijking",
				rank_corr: "betere volgorde",
				level_bias: "beter niveau",
				mean_error: "kleinere fout"
			}
		}
	},
	en: {
		menu: {
			label: "Main menu",
			plan: "Plan",
			sets: "Sets",
			battery: "Battery",
			settings: "Settings",
			diagnostics: "Diagnostics",
			savings: "Savings",
			stroom: "Power"
		},
		header: {
			live: "Active",
			shadow: "Shadow",
			live_title: "ZEPHYR controls the battery",
			shadow_title: "Shadow mode: ZEPHYR calculates but does not control"
		},
		mode: {
			standby: "Standby",
			zero_meter: "Zero on the meter",
			fast_charge: "Fast charge",
			fast_discharge: "Fast discharge",
			dynamic_forecasting: "Dynamic Forecasting"
		},
		action: {
			standby: "Standby",
			charge: "Charging",
			deliver: "Delivering",
			hold: "Holding",
			hold_export: "Holding, solar to the grid",
			export: "Exporting",
			blocked: "Blocked",
			calibration: "Calibration"
		},
		now: {
			title: "Now",
			waiting: "Waiting for the first measurement…",
			shadow_note: "What ZEPHYR would do (shadow mode).",
			p1_import: "P1 · import",
			p1_export: "P1 · export",
			p1_zero: "P1",
			p1_computed: "Computed",
			p1_measured: "measured",
			p1_computed_hint: "Computed: what the meter would show if ZEPHYR were in control. Measured now: {measured}.",
			curtail_shadow: "Would curtail to {pct} % now (shadow mode: writes nothing).",
			p1_measured_both: "measured: grid {grid}, battery {battery}",
			curtail_title: "Curtailed (negative export price)",
			curtail_sets: "Zendure set",
			curtail_no_export: "does not export",
			curtail_off: "off",
			curtail_pct: "at {pct} %"
		},
		battery: {
			title: "Battery",
			of: "{energy} of {capacity}",
			limits: "Limits {min}–{max} %",
			buffer: "buffer {value} %",
			sets: "{online} of {total} sets online",
			set: "1 set",
			set_offline: "set offline",
			unknown: "No data from the set yet",
			rte: "RTE {value}",
			rte_title: "Round-trip efficiency: delivered ÷ charged, corrected for the change in SoC, over the last 7 days (or fewer if the cost log is shorter). Same as on the screen Accu.",
			eta_empty: "Empty in",
			eta_full: "Full in",
			eta_hm: "±{h} h {m} min",
			eta_m: "±{m} min",
			eta_days: "±{d} days",
			eta_at: "around {time}",
			eta_title: "At the power of now, to the lower limit (with buffer) or the upper limit. An estimate: the power changes with use and the plan."
		},
		next: {
			title: "Next step",
			in: "in {time}",
			now: "now",
			hours: "{h} h {m} min",
			minutes: "{m} min",
			at: "{time} · {action}",
			tomorrow: "tomorrow {time} · {action}",
			charge: "{kwh} from the grid, {price} on average.",
			deliver: "{kwh} from the battery; power then costs {price} on average.",
			export: "{kwh} exported for {price} on average.",
			hold: "The battery keeps its charge; power then costs {price} on average.",
			hold_export: "The battery keeps its charge and solar goes to the grid: exporting pays more now than storing; power then costs {price} on average.",
			indicative: "Indicative: tomorrow's prices are not known yet.",
			none: "No more changes in the plan.",
			no_price_source: "Choose a price source in the options to get a plan.",
			no_prices: "No prices since {time}; ZEPHYR keeps the grid at zero.",
			price_now: "Power costs {price} now"
		},
		status: {
			loading: "Loading ZEPHYR…",
			not_loaded: "ZEPHYR is not loaded. Check the integration under Settings → Devices & services.",
			disconnected: "No connection to Home Assistant. The values below are from {time}.",
			reloading: "ZEPHYR is reloading…",
			coming: "This screen comes in a later version of the panel."
		},
		plan: {
			title: "Prices and plan",
			title_today: "today",
			title_tomorrow: "tomorrow",
			title_both: "today and tomorrow",
			period: "Period",
			today: "Today",
			tomorrow: "Tomorrow",
			both: "48 hours",
			now: "Now · {time}",
			per_kwh: "per kWh, all-in",
			unknown: "not known yet",
			expected_at: "usually around 13:00",
			known_at: "known since {time}",
			sun_day: "sun expected {kwh}",
			sun_today: "sun today {kwh}",
			sun_rest: "{kwh} still to come",
			stats: "avg {avg} · lowest {low} · highest {high}",
			no_prices: "No prices for now. ZEPHYR keeps the grid at zero until prices are back.",
			reserve: "Saved prices: the price source has no price for now yet.",
			indicative: "Tomorrow's prices are not known yet. The plan for tomorrow is indicative (today's pattern, striped).",
			indicative_forecast: "Tomorrow's prices are not known yet. The plan for tomorrow uses the {name} forecast (striped).",
			no_quarters: "No prices for this period.",
			now_short: "now",
			indicative_short: "indicative",
			tip_buy: "Buy {price}",
			tip_sell: "Export {price}",
			tip_soc: "SOC after this quarter {soc}",
			tip_energy: "Solar {solar} · house {load}",
			aria: "Prices per quarter; lowest {low} at {low_time}, highest {high} at {high_time}. Arrow keys show a quarter.",
			legend_price: "Price per quarter",
			legend_soc: "SOC expected",
			legend_past: "Lighter = past (what actually happened)",
			mode_note: "This is what the plan would be. ZEPHYR now follows the mode {mode}.",
			shadow_note: "ZEPHYR calculates this plan but does not control the battery (shadow mode).",
			tip_empty: "Battery empty: delivers as soon as there is charge again",
			legend_empty: "Battery empty (nothing left above minimum and buffer)",
			legend_soc_past: "SOC measured",
			actual: "actual",
			no_record: "Not recorded (HA was off)",
			tip_soc_past: "SOC after this quarter {soc} (measured)",
			tip_energy_past: "Solar {solar} · house {load}",
			legend_solar: "Solar",
			tip_airco: "Not from the battery {kwh}",
			legend_solar_over: "Solar to spare (battery can charge)",
			spread: "spread {value}",
			spread_title: "How much more the most expensive quarter costs than the day's mean. A rough measure of what delivering at the most expensive moments earns, before losses (about 14 %) and wear. With a mean around zero or negative: the difference in euro.",
			tip_appliances: "Appliances: {kwh}",
			runs_label: "Planned appliances",
			curtail_mark: "Solar surplus is curtailed",
			tip_curtail: "Export price {price}: solar surplus {kwh} is curtailed",
			tip_export_cost: "Exporting costs {euro} (no curtailing set up)",
			neg_today: "Today {hours} h of negative export price. Curtailing is off; that is expected to cost {euro}.",
			neg_tomorrow: "Tomorrow {hours} h of negative export price. Curtailing is off; that is expected to cost {euro}.",
			neg_both: "Today and tomorrow {hours} h of negative export price. Curtailing is off; that is expected to cost {euro}.",
			neg_link: "Change the setting →",
			legend_negative: "Negative export price",
			fc_would: "would {action} now",
			fc_used: "plan uses it",
			fc_source: "source: {name}",
			fc_action_L: "charge",
			fc_action_H: "hold",
			fc_action_H0: "hold, solar to the grid",
			fc_action_N: "deliver",
			fc_action_X: "export",
			fc_label: "Forecast",
			fc_stats: "avg. {avg} · lowest {lowat} · highest {at}",
			fc_info: "for information only",
			legend_price_bands: "Price: cheap · normal · dear",
			fc_info_label: "What the forecast in the chart means",
			fc_info_bar_low: "Bar: the price the planner uses, the low side of the forecast.",
			fc_info_bar_mid: "Bar: the price the planner uses, the middle forecast.",
			fc_info_line: "Dashed line: the middle forecast.",
			fc_info_band: "Area: the band from low to high. About 8 in 10 prices fall inside it.",
			fc_info_careful: "The planner is careful and uses the low side of the forecast.",
			fc_old: "Forecast of {when}: {h} hours old at the first forecast quarter.",
			fc_anchor: "Adjusted by {d} to the last known prices, fading over 24 hours."
		},
		blocks: {
			title: "Blocks",
			none: "No blocks in the plan.",
			tomorrow: "tomorrow",
			charge: "{kwh} · avg {price}",
			deliver: "{kwh} · power avg {price}",
			hold: "power avg {price}",
			hold_export: "solar to the grid · power avg {price}",
			export: "{kwh} · avg {price}",
			what_charge: "Charging from the grid",
			what_deliver: "Delivering to the house",
			what_hold: "Holding",
			what_export: "Export surplus",
			indicative: "indicative",
			title_today: "Blocks today",
			title_tomorrow: "Blocks tomorrow",
			title_both: "Blocks, 48 hours",
			none_tomorrow: "No blocks for tomorrow yet.",
			solar: "charges ± {kwh} from solar",
			what_hold_export: "Holding"
		},
		why: {
			title: "Why this plan",
			cheapest: "Cheapest charging: {time} ({price} on average).",
			peak: "Most expensive moment: {time} ({price}). That is where the battery saves the most.",
			no_charge: "Charging from the grid is not cheaper than waiting in this period; the battery uses what it has.",
			indicative: "Tomorrow is still indicative; prices usually come around 13:00 and the plan is then recalculated.",
			title_today: "Why this plan, today",
			title_tomorrow: "Why this plan, tomorrow",
			title_both: "Why this plan",
			solar: "The sun charges the battery {day}between {from} and {to} (± {kwh}).",
			b: {
				cost: "A kWh then costs {cost} in the battery (loss and wear included).",
				later: "Later it replaces power at {later} on average.",
				later_gain: "Later it replaces power at {later} on average: saves about {gain}.",
				limit_full: "At {time} the battery is full ({soc}).",
				limit_enough: "Up to {soc}: charging more gains nothing later.",
				earlier_dearer: "Charging earlier costs more: before {time} {price}.",
				charge_solar: "Solar surplus goes into the battery.",
				hold_for_later: "The charge is worth more later: from {from} {later} on average.",
				hold_for_later_peak: "The charge is worth more later: from {from} {later} on average, peak {peak} at {at}.",
				hold_wait_cheaper: "The battery is empty; charging waits for {time}, then {price}.",
				hold_empty: "The battery is empty and charging from the grid does not pay now.",
				buffer: "The planner keeps a {buffer} buffer for unexpected use (setting Buffer). If use turns out higher, the battery delivers down to {min}.",
				hold_full: "The battery is full; delivering does not pay now.",
				hold_no_gain: "Delivering now gains no more than keeping it: the price does not rise later.",
				hold_calibration: "Calibration: the battery stays full until the set is done.",
				hold_export: "Solar goes to the grid for {price} per kWh; the battery keeps its charge.",
				deliver: "Power then costs more than the {cost} the charge cost.",
				deliver_start: "Power then costs {later} on average; the battery delivers what was already in it.",
				export: "Exporting earns {price} per kWh, more than recharging later costs ({later}).",
				export_plain: "Exporting earns {price} per kWh.",
				empty_from: "Empty from {time}",
				avg: "avg. {price}",
				no_grid_charge_title: "No charging from the grid",
				no_grid_charge: "The largest price difference is too small after loss and wear.",
				saving_today: "Expected rest of today: {cost} power cost, without battery {without} · saving about {saving}",
				saving_day: "Expected {day}: {cost} power cost, without battery {without} · saving about {saving}",
				buffer_used_title: "Buffer used from {time}",
				buffer_used: "The battery delivers {kwh} from the buffer ({buffer}): at {time} it recharges cheaper.",
				buffer_used_no_refill: "The battery delivers {kwh} from the buffer ({buffer}): it recharges cheaper later.",
				limit_solar: "No further: during the day the sun fills the battery (± {kwh}).",
				sun_today: "Sun today ± {kwh}",
				sun_day: "Sun {day} ± {kwh}",
				sun_to_battery: "{kwh} into the battery",
				sun_to_house: "{kwh} straight to the house",
				sun_to_grid: "{kwh} to the grid",
				sun_no_battery: "{parts}; nothing left for the battery.",
				room_solar: "Making room for the sun: from {time} the battery would be full and {kwh} of sun would no longer fit (it would go to the grid at {price}).",
				room_export_solar: "Exporting now earns {now}; later the same sun would earn {then}.",
				room_gain: "Saves about {gain}.",
				room_negative: "Making room for negative prices: {from}–{to} charging pays you (lowest {price}), and then {kwh} of room is needed.",
				room_negative_short: "Making room for negative prices ({from}–{to}, lowest {price}).",
				room_foot_solar: "The plan makes {kwh} of room for the sun before {time}.",
				room_foot_negative: "The plan makes {kwh} of room for negative prices before {time}."
			}
		},
		sets: {
			none: "No set found yet.",
			summary: "Summary",
			batteries: "Batteries",
			all_online: "{n} · all online",
			some_offline: "{n} · not all online",
			soc_spread: "SOC spread",
			cell_spread_today: "Cell spread today",
			set: "Set {n}",
			packs_n: "{n} batteries",
			power: "Power",
			solar: "Solar",
			inverter: "Inverter",
			last_full: "Last 100 %",
			today: "today",
			unknown: "unknown",
			switches: "Switches",
			switches_n: "{n} in 24 h",
			switches_tip: "of which asked by ZEPHYR: {n}",
			limits: "Limits in the set",
			add: "+ Add set",
			max_sets: "At most 6 sets",
			in_set: "Batteries in the set",
			pack_power_note: "Power on the battery side · − = delivering",
			built_in: "Built-in",
			pack: "Battery {n}",
			unknown_type: "unknown type",
			temp: "Temperature",
			cells: "Cells",
			cell_delta: "Cell difference",
			cell: {
				good: "Good",
				balancing: "Balancing",
				imbalance: "Imbalance",
				null: "–"
			},
			cell_note: "Cell difference = highest minus lowest cell voltage in the battery (the set reports per 10 mV). In the middle of the charge it says little: the voltage of LiFePO4 is flat there. It is judged when the battery is (nearly) full with a small current (at most 0.1 C): up to 30 mV Good, up to 100 mV Balancing (normal near full; the set works it away), above that Imbalance.",
			activity_title: "What the set did · last 24 hours",
			no_activity: "No quarters in the cost log yet.",
			status: {
				offline: "Offline",
				fault: "Fault",
				calibrating: "Calibrating",
				bypass: "Bypass",
				standby: "Standby",
				charging: "Charging",
				discharging: "Delivering",
				full: "Full",
				empty: "Empty"
			},
			not_judged: "judged when full",
			not_judged_title: "The cell difference is judged when the battery is (nearly) full and the current is small.",
			days_title: "What the battery did per day · last 7 days",
			days_solar: "charged from solar",
			days_grid: "charged from grid",
			days_house: "delivered to house",
			days_export: "delivered to grid",
			days_note: "kWh at the battery side of the inverter (AC) · today so far",
			days_up: "charged ↑",
			days_down: "delivered ↓",
			days_charged: "Charged",
			days_charged_sub: "solar + grid",
			days_delivered: "Delivered",
			days_delivered_sub: "house + grid",
			days_cycles: "Cycles",
			days_soc: "SoC",
			days_soc_sub: "lowest – highest",
			days_week: "Week",
			days_week_charged: "charged {kwh} kWh (solar {solar} · grid {grid})",
			days_week_delivered: "delivered {kwh} kWh",
			days_week_cycles: "{n} cycles",
			days_week_efficiency: "efficiency {pct}",
			days_week_price: "from grid avg. {price}/kWh",
			days_explain: "Cycles = delivered ÷ usable capacity ({usable} kWh between the limits). Efficiency = delivered ÷ charged over the week, corrected for the change in SoC. From the cost log, per closed quarter.",
			days_n: "{n} days",
			edit_aria: "Edit {name}",
			phase_unknown: "phase ?",
			phases: "Phases",
			phase_unknown_note: "Phase unknown: ZEPHYR then assumes the worst case.",
			edit_title: "Edit {name}",
			close: "Close",
			name: "Name",
			phase: "Phase",
			phase_dont_know: "Don't know",
			recognise: "Recognise",
			model: "Model",
			serial: "Serial number",
			copy: "copy",
			copied: "copied",
			ip: "IP address",
			power_now: "Power now",
			live: "live",
			recognise_help: "The serial number is on the inverter's rating plate and in the Zendure app. To recognise a set: switch something on and see which set's power changes. The phase is needed to protect the main fuse when charging from the grid.",
			cancel: "Cancel",
			save: "Save",
			packs_1: "1 battery",
			max_charge: "Charge max {w}",
			max_deliver: "Deliver max {w}",
			model_max: "(model: {w})",
			limits_more: "More about the maximum power",
			limits_lower: "The set itself reports {w}. That was probably set in the Zendure app or by another system. ZEPHYR keeps to what the set reports.",
			blocked_charge: "Charging blocked (0 W): the set reports max charge 0 W.",
			blocked_deliver: "Delivering blocked (0 W): the set reports max deliver 0 W.",
			limit_changed_charge: "charge changed at {time} (was {w})",
			limit_changed_deliver: "deliver changed at {time} (was {w})",
			together: "Together",
			asked: "asked {w}",
			asked_label: "Asked",
			dist_active: "active",
			dist_rest: "resting",
			dist_blocked: "Start failed, skipped for a while ({min} min).",
			start_time: "Start time",
			start_time_v: "cold {cold} s, awake {awake} s",
			og: {
				title: "Off-grid socket",
				on: "On",
				off: "Off",
				eco: "Economic",
				power_now: "{w} now",
				off_now: "Switched off",
				waiting: "Waiting for the set…",
				failed: "The set did not take it and is still {state}. Try again or check the Zendure app.",
				shadow: "Shadow mode: ZEPHYR does not switch the socket.",
				awake: "Delivering power: the set does not go into standby."
			},
			sf: {
				now_deliver: "Delivering {w} kW of {limit} kW, since {since}",
				now_charge: "Charging {w} kW of {limit} kW, since {since}",
				cause_heat: "Probably too warm: {temps}.",
				cause_low_soc: "Battery nearly empty; the set limits itself.",
				cause_unknown: "The set gives no reason.",
				inv: "inverter {c} °C",
				pack: "battery {c} °C",
				holds: "ZEPHYR asks no more than the set reaches.",
				past_1: "Last 24 h once less than asked:",
				past_n: "Last 24 h {n} times less than asked, last:",
				last: "{from}–{until}, avg {mean} of {limit} kW ({cause}).",
				short_heat: "heat",
				short_low_soc: "nearly empty",
				short_unknown: "reason unknown",
				holds_heat: "ZEPHYR asks no more than the set reaches and goes back up as it cools down.",
				cause_stuck: "The set seems stuck: its power does not follow the command. Restart the set: off with the button (6 s), wait 3 minutes, on again.",
				short_stuck: "seems stuck"
			},
			cycles_before: "Cycles before ZEPHYR",
			cycles_before_help: "ZEPHYR counts from its installation. Fill in what the set already had (e.g. from the Zendure app) if you want to see the total. Another integration may count cycles differently; small differences are normal. Empty = 0.",
			cycles_before_bad: "Enter a number between 0 and 100,000.",
			cal_short: "Calibrating · delivering waits until {until} at the latest",
			cal_latest: "delivering again by {until}",
			cal_what: "The set adjusts its state of charge and does not deliver meanwhile; charging is allowed. Then ZEPHYR delivers by the plan again.",
			calibrating_packs: "While calibrating, a battery may rest or show another state of charge; that is part of it.",
			cal_stat: "Calibration",
			cal_stat_v: "running · until {until} at the latest",
			calibrating_since: "Calibrating since {since}",
			calibrating_note: "The set is correcting its state of charge. Delivering waits until it is done, at the latest until {until}; charging is allowed.",
			pack_idle: "Not taking part",
			pack_idle_deliver: "The set is delivering, but this battery is resting (0 W). If it stays like this while the set delivers less than asked, restart the set.",
			pack_idle_charge: "The set is charging, but this battery is resting (0 W).",
			pref_first: "first",
			pref_after: "after",
			pref_title: "Preferred set: delivers and charges first when one set is enough",
			rank: "Order",
			rank_v: "delivering {deliver} · charging {charge}",
			group: "Circuit",
			group_by_phase: "By phase",
			group_hint_phase: "Sets on the same phase share a 16 A circuit, unless you fill in a group fuse in Settings.",
			group_hint_own: "Sets in circuit {group} share one circuit; its fuse is the group fuse in Settings (empty: 16 A).",
			fuse_phase: "on {phase}",
			fuse_group: "circuit {group}",
			fuse_unknown: "sets without a phase",
			fuse_all: "all sets together",
			fuse_capped: "{sets}: together at most {w}, {a} A circuit {where}.",
			fuse_capped_default: "{sets}: together at most {w}, {a} A circuit {where} (default; change per set or in Settings)."
		},
		settings: /* @__PURE__ */ JSON.parse("{\"title\":\"Settings\",\"groups\":{\"battery\":\"Battery and limits\",\"sources\":\"Sources\",\"tariffs\":\"Tariffs\",\"planner\":\"Planner\",\"corrections\":\"Large consumers\",\"testing\":\"Test phase\",\"vacation\":\"Vacation\",\"house\":\"Appliances\"},\"default\":\"standard: {value}\",\"none\":\"empty\",\"yes\":\"on\",\"no\":\"off\",\"more\":\"More about {label}\",\"readonly\":\"Only an administrator can change settings.\",\"reload_note\":\"Changes in this group are saved together; ZEPHYR then restarts briefly.\",\"supplier_note\":\"With a supplier the amounts come from the tariff table ({source}). An empty field follows the table; fill in an amount of your own to override it.\",\"status\":{\"unset\":\"not set\",\"missing\":\"not found: {entities}\",\"ok\":\"working\",\"interval\":\"reports every {s} s\",\"slots\":\"{n} prices in the sensor\",\"unavailable\":\"unavailable\",\"climate\":\"{mode} · {action}\",\"no_step\":\"no measurement yet\",\"steps\":\"a step of {kwh} kWh every {every}\",\"no_prices\":\"This sensor has no prices for today/tomorrow; the planner cannot plan.\",\"supplier_all_in\":\"This is your supplier's all-in price. ZEPHYR needs the bare market price (Nord Pool, ENTSO-E or EnergyZero) and calculates your supplier's price itself. Choose a market source, and your supplier under Tariffs.\"},\"own\":\"Own tariffs\",\"options\":{\"single\":\"One sensor (import − export)\",\"import_export\":\"Two sensors (import and export)\",\"heat\":\"Heating\",\"cool\":\"Cooling\",\"dry\":\"Drying\",\"fan_only\":\"Fan\",\"heat_cool\":\"Heating/cooling\",\"auto\":\"Auto\",\"off\":\"Off\",\"curtail_off\":\"Off (exported, costs money)\",\"curtail_external\":\"Another system curtails\",\"curtail_zephyr\":\"ZEPHYR curtails\",\"indicative\":\"Indicative (show only)\",\"use\":\"Take into account\",\"low\":\"Low (careful)\",\"mid\":\"Middle\",\"1\":\"1 phase\",\"3\":\"3 phases\",\"23\":\"23:00–07:00 (most used)\",\"21\":\"21:00–07:00\",\"NL\":\"Netherlands\",\"BE\":\"Belgium\",\"VL\":\"Flanders\",\"WAL\":\"Wallonia\",\"BRU\":\"Brussels\"},\"fields\":{\"min_soc\":{\"label\":\"Minimum state of charge\",\"help\":\"Below this the battery stops delivering.\",\"more\":\"Default 10 %, as Zendure advises. Lower gives more usable energy, but the battery may then have trouble charging.\"},\"max_soc\":{\"label\":\"Maximum state of charge\",\"help\":\"Above this the battery stops charging.\",\"more\":\"Default 100 %: the whole battery is usable and the set reaches 100 % regularly by itself, which resets its SOC reading and balances the cells.\"},\"p1_source\":{\"label\":\"P1 measurement\",\"help\":\"One sensor with net power, or import and export separately.\",\"more\":\"Choose One sensor if your meter gives one power that goes negative when exporting (usually a P1 dongle such as HomeWizard). Choose Import and export with two separate sensors (DSMR integration). The more often the meter reports, the better: DSMR 5 reports every second, DSMR 4 every 10 s. If the meter is silent for more than 10 s, ZEPHYR stops safely.\"},\"p1_entity\":{\"label\":\"P1 sensor (net)\",\"help\":\"Grid power: + = import, − = export.\",\"more\":\"A power sensor in W or kW, positive when importing. For example Active power of a HomeWizard P1 meter. Not the kWh counter.\"},\"p1_import_entity\":{\"label\":\"P1 import\",\"help\":\"Power from the grid.\",\"more\":\"For example Power consumption of the DSMR integration (in kW or W). ZEPHYR uses import − export.\"},\"p1_export_entity\":{\"label\":\"P1 export\",\"help\":\"Power to the grid.\",\"more\":\"For example Power production of the DSMR integration. Must belong to the same meter as the import sensor.\"},\"price_entity\":{\"label\":\"Price sensor\",\"help\":\"Choose the bare market price (without VAT and margin): Nord Pool, ENTSO-e or EnergyZero. Your supplier and its margin you choose under Tariffs.\",\"more\":\"For example the Nord Pool integration (Marketplace), HA's own Nord Pool integration, or the ENTSO-e integration (Marketplace; the sensor *Average electricity price*, with VAT 0 and no price template). Area NL, prices per quarter without taxes: ZEPHYR adds markup, tax and VAT itself. Tomorrow's prices arrive around 13:00. Without a price sensor ZEPHYR makes no plan and only keeps the meter at zero.\"},\"solar_forecast_entity\":{\"label\":\"Solar forecast\",\"help\":\"Solcast: pick one sensor (today or tomorrow); ZEPHYR finds the other days itself. With half-hour detail. Empty: the solar forecast of HA's Energy dashboard.\",\"more\":\"Recommended: Solcast (free for home use), most precise per half hour. Pick Forecast today or Forecast tomorrow; ZEPHYR adds the other day itself. Not Forecast remaining today (no half-hour detail). Leaving it empty works with any source in HA's Energy dashboard (Forecast.Solar, Open-Meteo …), per hour. Without a forecast the planner uses yesterday's yield.\"},\"excluded_energy_entity\":{\"label\":\"Air conditioner: energy counter\",\"help\":\"kWh counter of a load the battery may not feed.\",\"more\":\"A kWh counter of the air conditioner only, e.g. from a smart plug or sub-meter, or the energy sensor of the air conditioner integration. ZEPHYR does not deliver for it while it runs in a blocked mode; the rest of the house still comes from the battery.\"},\"excluded_climate_entity\":{\"label\":\"Air conditioner: climate entity\",\"help\":\"Says at once whether it runs and in which mode.\",\"more\":\"The air conditioner's climate entity. With it ZEPHYR sees right away whether it is on and whether it heats or cools. Without: it never comes from the battery and ZEPHYR only notices a stop from the counter.\"},\"excluded_hvac_modes\":{\"label\":\"Air conditioner: not from the battery when\",\"help\":\"Modes in which the battery does not feed it.\",\"more\":\"Default heating: in winter the air conditioner uses a lot, and grid power is then often cheaper than battery power. Also choose cooling if it must never come from the battery.\"},\"cost_import_counters\":{\"label\":\"Import counters\",\"help\":\"The kWh counters of your smart meter (tariff 1 and 2).\",\"more\":\"Choose both kWh counters of your smart meter: Energy consumption (tarif 1) and (tarif 2). This is more precise than adding up power; for the cost log and savings.\"},\"cost_export_counters\":{\"label\":\"Export counters\",\"help\":\"The kWh counters for export (tariff 1 and 2).\",\"more\":\"Choose both export counters: Energy production (tarif 1) and (tarif 2). For the cost log.\"},\"tariff_supplier\":{\"label\":\"Energy supplier\",\"help\":\"Your supplier from the central tariff table, or own tariffs.\",\"more\":\"If your supplier is in the list, pick it: energy tax, VAT, margins and solar bonus come from the table and follow new tariffs. Every margin below can be overridden. If it is not in the list, pick Own tariffs and fill in your margins.\"},\"tariff_markup_import\":{\"label\":\"Import margin\",\"help\":\"On top of the market price, excl. VAT. Empty = the table.\",\"more\":\"What the supplier charges per kWh on top of the market price, excl. VAT. Empty: your supplier's value from the table (shown with source and date). With own tariffs: empty = 0.\"},\"tariff_markup_export\":{\"label\":\"Export margin\",\"help\":\"Added to the market price (negative = a fee), excl. VAT. Empty = the table.\",\"more\":\"What you get per exported kWh outside net metering on top of the market price, excl. VAT. If your supplier keeps a fee, enter it negative, e.g. −0.02. Empty: the table's value.\"},\"tariff_markup_export_in_saldo\":{\"label\":\"Export margin within net metering\",\"help\":\"Until 2027, excl. VAT. Empty = the table.\",\"more\":\"What you get per exported kWh within net metering on top of the market price, excl. VAT. Usually the import margin (the supplier gives it back). Empty: the table's value, otherwise the import margin.\"},\"tariff_certificates_kwh\":{\"label\":\"Green power and CHP certificates\",\"help\":\"Your supplier's contribution per kWh, excl. VAT.\",\"more\":\"Flemish suppliers charge a contribution per kWh for green power and CHP certificates, usually around 1.5 c€/kWh (0.015 €/kWh). It is on the tariff card. Empty: the value from the tariff table.\"},\"tariff_fixed_month\":{\"label\":\"Fixed costs per month\",\"help\":\"Supply and network costs minus tax credit.\",\"more\":\"Fixed supply charge + grid operator charge − energy tax reduction, per month including VAT. On your annual bill or tariff sheet. Only for the cost log; does not change the plan.\"},\"tariff_advance_month\":{\"label\":\"Advance payment per month\",\"help\":\"Your monthly advance.\",\"more\":\"The amount you pay your energy supplier in advance every month, including VAT. Savings shows whether this month's bill is expected to come out lower or higher. Empty = no comparison.\"},\"plan_wear_cost\":{\"label\":\"Wear cost\",\"help\":\"Per kWh through the battery.\",\"more\":\"Default € 0.01 per kWh. Together with the cost per charge start this was the cheapest over a year in the backtest, wear included. The full wear is roughly the purchase price divided by what the battery delivers in its life (e.g. € 3,000 / 6,000 cycles / 10 kWh ≈ € 0.05). Higher = the battery only works at larger price differences.\"},\"plan_grid_charge_cost\":{\"label\":\"Grid charging threshold\",\"help\":\"Minimum gain per kWh to charge from the grid.\",\"more\":\"Default € 0.01. Charging from the grid only happens when it earns at least this much per kWh, after losses and wear. Higher = less often charging from the grid for a small gain.\"},\"plan_charge_start_cost\":{\"label\":\"Cost per charge start\",\"help\":\"Per start of charging from the grid.\",\"more\":\"Default € 0.02. Only counts in the planner's choice, not in the costs. A continuous charge block pays it once, separate blocks each again. Higher = fewer scattered charge blocks.\"},\"plan_allow_export\":{\"label\":\"Export surplus smartly\",\"help\":\"ZEPHYR may export power from the battery to the grid when that earns more than it costs later.\",\"more\":\"Two moments. When negative prices are coming, ZEPHYR exports the battery beforehand at the most expensive moments and charges it full during the negative prices. When the battery holds more than needed until the sun takes over (say 50 % while 20 % is enough), it exports the difference, only when the forecast is certain enough. It counts ± 15 % loss and wear. With net metering (until 2027) it rarely pays. Off by default.\"},\"plan_load_margin\":{\"label\":\"Consumption margin\",\"help\":\"Plan with more consumption than learned.\",\"more\":\"Default 0 %; 5–15 % if the battery runs empty too early on busy evenings. The planner then counts on that much more consumption than learned.\"},\"plan_buffer\":{\"label\":\"Buffer\",\"help\":\"Part of the battery the planner keeps free.\",\"more\":\"Default 0 %; e.g. 10 % if you want a reserve for unexpected consumption. The planner does not plan this part; the controller may use it when consumption turns out higher. The planner then refills it when that is cheap.\"},\"plan_buffer_release\":{\"label\":\"Use the buffer when a cheap refill comes within\",\"help\":\"Hours: when the battery can be refilled cheaply within this time, the plan may use the buffer. 0 = never.\",\"more\":\"Default 8 hours. On an expensive evening the battery then also delivers from the buffer, when it can be refilled within this time cheaply enough to pay off (after efficiency, wear and a € 0.05 margin). The plan refills the buffer afterwards. 0 = the buffer always stays.\"},\"live_off_after_restart\":{\"label\":\"Live control off after a restart (test phase)\",\"help\":\"Off (default): after a restart live control comes back on its own as soon as the P1 reports and the sets are online (if it was on). On: it stays off and you switch it on yourself.\",\"more\":\"Default off: after a restart live control comes back by itself. On only while testing, if you want to check after every restart before ZEPHYR controls the battery again.\"},\"vacation_when_away\":{\"label\":\"Vacation when nobody is home\",\"help\":\"On by itself after 24 hours with nobody home.\",\"more\":\"After 24 hours with nobody home (zone.home = 0) vacation turns on by itself: the planner then counts on low consumption. Off as soon as someone is back. Only works if phones with the HA app share their location.\"},\"workday_entity\":{\"label\":\"Workday sensor\",\"help\":\"Holidays count as weekend days.\",\"more\":\"Install the Workday integration (your country) and choose its sensor. Public holidays then count as weekend days in the consumption profile. Without a sensor Monday to Friday are workdays.\"},\"curtail_negative\":{\"label\":\"Surplus solar at a negative price\",\"help\":\"What happens to surplus solar when the export price is below zero. Off: it is exported and costs money, the planner makes room in the battery first. Another system: an inverter limiter curtails it by itself. ZEPHYR: ZEPHYR blocks export of the sets' own panels and curtails the inverters below.\",\"more\":\"With net metering (until 2027) the export price is rarely negative. Without it, it happens on sunny afternoons in spring and summer. Choose ZEPHYR if your inverter can be limited via HA (e.g. SolarEdge via Modbus), Other system if something else already does it.\"},\"solar_energy_entities\":{\"label\":\"Solar counters\",\"help\":\"Increasing kWh counters of your inverters, summed.\",\"more\":\"The increasing kWh counters of your inverters, e.g. Lifetime energy of SolarEdge; several (an inverter plus micro-inverters) are summed. The same as under Solar panels in the Energy dashboard. Used for the house consumption, the cost log and correcting the solar forecast. When one counter is briefly unknown, ZEPHYR skips that reading.\"},\"solar_power_entities\":{\"label\":\"Solar panel power\",\"help\":\"Power sensors (W) of inverters, added up.\",\"more\":\"Power in W of inverters not connected to a Zendure set, e.g. AC power of SolarEdge; several are added up. Not the PV of the Zendure set itself: ZEPHYR already reads that. Empty: ZEPHYR estimates it from the solar counter (coarser, lags behind).\"},\"curtail_in_shadow\":{\"label\":\"Curtail also in shadow mode\",\"help\":\"Off: in shadow mode ZEPHYR only calculates curtailing and writes nothing to the inverter.\",\"more\":\"Turn on when another system controls the battery and ZEPHYR only curtails the inverter. Outside a negative price ZEPHYR leaves the inverter alone: it only sets its own limit back to 100 %, and switches the switch only when the price turns.\"},\"calibration_days\":{\"label\":\"Calibration after days\",\"help\":\"After this many days without 100 % the planner charges the battery full and lets the set calibrate.\",\"more\":\"Default 21 days; 0 = off. The longer the battery has not been full, the further the packs drift apart. From half of these days the planner looks for a cheap moment or sun to charge to full; on the last day it must.\"},\"price_forecast_entity\":{\"label\":\"Price forecast\",\"help\":\"Optional: a sensor of jeroen.nl or DynTarNL, to look past the known prices.\",\"more\":\"Install ha-jeroen-nl (with your own jeroen.nl API key) or DynTarNL (no key), both from the Marketplace, and choose a sensor of that integration here. With a DynTarNL sensor the planner uses DynTarNL's forecast. ZEPHYR itself never fetches anything from jeroen.nl or DynTarNL. Only forecast quarters after the last known price are used; the known prices always lead. With both integrations installed, ZEPHYR keeps track of which forecast was better (Diagnosis).\"},\"price_forecast_mode\":{\"label\":\"Use in the plan\",\"help\":\"Indicative: the plan stays the same. Take into account: the planner plans with the forecast.\",\"more\":\"Indicative: the diagnostics compare the plan with and without the forecast. Take into account: the planner also looks at the forecast days (by default: the day after the known prices, so after about 13:00 the day after tomorrow). The level of the forecast can be off, the trend is usually clear; with the value Low the planner stays careful. Blocks on forecast quarters stay indicative and do not count in the totals. The stored forecasts give a backtest after about 6 weeks.\"},\"price_forecast_days\":{\"label\":\"Forecast days\",\"help\":\"How many days past the last known price.\",\"more\":\"Default 1: before about 13:00 the forecast stands in for tomorrow; after that it adds the day after tomorrow. 0 = only store the forecast for the quality figures.\"},\"price_forecast_value\":{\"label\":\"Value from the band\",\"help\":\"Low is careful: no charging on an optimistic guess.\",\"more\":\"jeroen.nl gives an 80 % band (p10–p90). Low uses p10 for buying and export, so the planner does not charge for, or hold energy for, a peak that may not come. Middle uses the expected value. Without a band the expected value applies.\"},\"price_forecast_anchor\":{\"label\":\"Align with known prices\",\"help\":\"The forecast at the level of the last real prices.\",\"more\":\"A forecast from yesterday can be a day too dear or too cheap. ZEPHYR measures the difference between the last 6 hours of real prices and what the forecast said for those hours, and shifts the forecast by it: the full difference at the first unknown quarter, nothing after 24 hours. So there is no step at midnight. Off: ZEPHYR only measures whether it would help (diagnostics: mean_error_anchored).\"},\"price_forecast_epex\":{\"label\":\"Measure EpexPredictor\",\"help\":\"An extra price forecast, measured only.\",\"more\":\"EpexPredictor is an open-source forecast of the EPEX price from weather, wind and sun (github.com/b3nn0/EpexPredictor). On: ZEPHYR asks its free public service every 6 hours and keeps one run a day. Diagnose shows it next to jeroen.nl and DynTarNL, measured on the same quarters. The planner does not use it. After 14 days you see which source works best. The service gives no guarantee and may stop.\"},\"p1_l1_entity\":{\"label\":\"Power phase L1\",\"help\":\"Optional: power on phase L1. With two P1 sensors, the import on L1.\",\"more\":\"Only for the diagnostics (what the grid does per phase while sets switch) and later to recognise the phase of each set. For example Power consumption phase L1 of the DSMR integration, or Active power L1 of a HomeWizard meter.\"},\"p1_l1_export_entity\":{\"label\":\"Export phase L1\",\"help\":\"Optional: power to the grid on phase L1.\",\"more\":\"Belongs with the import sensor of the same phase, for example Power production phase L1 of the DSMR integration.\"},\"p1_l2_entity\":{\"label\":\"Power phase L2\",\"help\":\"Optional: power on phase L2. With two P1 sensors, the import on L2.\",\"more\":\"Only for the diagnostics (what the grid does per phase while sets switch) and later to recognise the phase of each set. For example Power consumption phase L1 of the DSMR integration, or Active power L1 of a HomeWizard meter.\"},\"p1_l2_export_entity\":{\"label\":\"Export phase L2\",\"help\":\"Optional: power to the grid on phase L2.\",\"more\":\"Belongs with the import sensor of the same phase, for example Power production phase L1 of the DSMR integration.\"},\"p1_l3_entity\":{\"label\":\"Power phase L3\",\"help\":\"Optional: power on phase L3. With two P1 sensors, the import on L3.\",\"more\":\"Only for the diagnostics (what the grid does per phase while sets switch) and later to recognise the phase of each set. For example Power consumption phase L1 of the DSMR integration, or Active power L1 of a HomeWizard meter.\"},\"p1_l3_export_entity\":{\"label\":\"Export phase L3\",\"help\":\"Optional: power to the grid on phase L3.\",\"more\":\"Belongs with the import sensor of the same phase, for example Power production phase L1 of the DSMR integration.\"},\"grid_phases\":{\"label\":\"Grid connection\",\"help\":\"How many phases your grid connection has.\",\"more\":\"On the meter or in the meter cupboard: 1×35 A is 1 phase, 3×25 A is 3 phases. With 3 phases you can choose a sensor per phase; ZEPHYR uses them for the diagnostics and later to recognise the phase of each set.\"},\"target_grid_deliver\":{\"label\":\"Grid target while delivering\",\"help\":\"What the battery aims for while it delivers. A small positive number keeps your meter on the import side.\",\"more\":\"Default +5 W. See also the explanation under Grid target.\"},\"target_grid_charge\":{\"label\":\"Grid target while charging\",\"help\":\"What the battery aims for while it charges from solar. Negative = a little export, so no grid power goes into the battery.\",\"more\":\"Default −30 W. Above 0 the battery charges that many watts from the grid.\"},\"max_charge_power\":{\"label\":\"Max charging power (total)\",\"help\":\"All sets together, in W. Empty = automatic: the sum of what the sets report.\",\"more\":\"Handy to stay below a group or main fuse. ZEPHYR shares this total over the sets; each set keeps its own maximum. Also an entity (0 = automatic), so an automation can change it.\"},\"max_deliver_power\":{\"label\":\"Max delivering power (total)\",\"help\":\"All sets together, in W. Empty = automatic: the sum of what the sets report.\",\"more\":\"ZEPHYR shares this total over the sets; each set keeps its own maximum. Also an entity (0 = automatic).\"},\"solar_start_power\":{\"label\":\"Start threshold\",\"help\":\"Average surplus before charging begins.\",\"more\":\"Average surplus over the start window before charging begins. Default 250 W. 0 = start as soon as the surplus is above the minimum power.\"},\"solar_start_window\":{\"label\":\"Start window\",\"help\":\"Over how many seconds the surplus is averaged.\",\"more\":\"Over how many seconds the surplus is averaged. Default 30 s. Longer = calmer, but a later start in a short sunny spell.\"},\"solar_stop_delay\":{\"label\":\"Stop delay\",\"help\":\"How long you import more than 50 W before charging stops.\",\"more\":\"How long you import more than 50 W before charging stops. A short dip puts charging at the minimum instead of off. Default 30 s. 0 = stop at once.\"},\"solar_min_on\":{\"label\":\"Minimum on-time\",\"help\":\"After a start the battery keeps charging at least this long.\",\"more\":\"After a start the battery keeps charging at least this long (at the minimum). Full or a change in the plan does stop it. Default 5 min. 0 = off.\"},\"main_fuse\":{\"label\":\"Main fuse\",\"help\":\"Amps per phase of your main fuse. Empty = by your connection: 35 A on one phase, 25 A on three.\",\"more\":\"On the meter or in the meter cupboard; in the Netherlands usually 1 × 35 A or 3 × 25 A. Only while charging from the grid (plan L or fast charging): ZEPHYR keeps the current per phase below main fuse × margin. If the house stays above it for more than 5 s, the battery charges less; after 60 s of calm it goes back up step by step. ZEPHYR only lowers its own charging; what the house draws itself, it cannot limit.\"},\"fuse_margin\":{\"label\":\"Margin on the fuse\",\"help\":\"How much of the main fuse ZEPHYR may use while charging from the grid.\",\"more\":\"Default 90 %. With 35 A that is 31.5 A, about 7.25 kW on one phase. Only while charging from the grid.\"},\"max_grid_import\":{\"label\":\"Maximum grid import\",\"help\":\"Optional, in W: the total import ZEPHYR does not exceed while charging from the grid. Empty = no limit.\",\"more\":\"While charging from the grid ZEPHYR keeps the total import (house + battery) below this value by charging less. ZEPHYR only lowers its own charging: what the house or a charge point draws itself, it cannot limit. The main fuse is always guarded (empty = 35 A on one phase, 25 A on three, × the margin); the lowest limit counts. With a capacity tariff this keeps the battery from raising your peak; it does not lower the peak. Example: 1 × 35 A ≈ 7,000 W with margin; if your car charges at 7.4 kW, fill in e.g. 7,000 W.\"},\"swap_kwh\":{\"label\":\"Minimum difference to swap\",\"help\":\"A set that is idle takes over only when it holds this many kWh more (delivering) or less (charging), and differs at least 5 percentage points. This avoids swapping all the time: every swap is a start. Not for the preferred set.\",\"more\":\"Example: two sets of 1.92 kWh. Set A delivers at 50 % (0.96 kWh), set B is idle at 72 % (1.38 kWh): 0.42 kWh and 22 points apart, B takes over. At 65 % (0.08 kWh apart) nothing happens yet. With 0.4 kWh, three sets of 1.92 kWh at 200 W night use swap about 3 times a night instead of ~19. 0 = only the 5 points.\"},\"group_fuse\":{\"label\":\"Circuit of the sets\",\"help\":\"Empty: one 16 A circuit per phase (sets on different phases never share a circuit). Filled in without a group per set: all sets together on one circuit of that many A.\",\"more\":\"When you give the sets a group (A–D) under Sets, the sets in the same group share its fuse, and this number is the fuse of each group. Sets with an unknown phase count as one group. Per group the sets together charge and deliver no more than circuit × 230 V × margin (16 A: about 3.7 kW at 100 %).\"},\"p1_l1_current_entity\":{\"label\":\"Current phase L1\",\"help\":\"Optional: the current (A) on phase L1, e.g. Current phase 1 of the HomeWizard P1.\",\"more\":\"The most accurate for guarding the main fuse. Without a current sensor ZEPHYR uses power ÷ voltage.\"},\"p1_l2_current_entity\":{\"label\":\"Current phase L2\",\"help\":\"Optional: the current (A) on phase L2.\",\"more\":\"See Current phase L1.\"},\"p1_l3_current_entity\":{\"label\":\"Current phase L3\",\"help\":\"Optional: the current (A) on phase L3.\",\"more\":\"See Current phase L1.\"},\"p1_l1_voltage_entity\":{\"label\":\"Voltage phase L1\",\"help\":\"Optional: the voltage (V) on phase L1.\",\"more\":\"Without a current sensor ZEPHYR uses power ÷ this voltage; without a voltage 230 V.\"},\"p1_l2_voltage_entity\":{\"label\":\"Voltage phase L2\",\"help\":\"Optional: the voltage (V) on phase L2.\",\"more\":\"See Voltage phase L1.\"},\"p1_l3_voltage_entity\":{\"label\":\"Voltage phase L3\",\"help\":\"Optional: the voltage (V) on phase L3.\",\"more\":\"See Voltage phase L1.\"},\"tariff_fixed_supply\":{\"label\":\"Supply rate (incl. VAT)\",\"help\":\"Per kWh, as on your tariff sheet (normal or single rate), without energy tax.\",\"more\":\"Fill in the amounts per kWh from your contract or tariff sheet. The supply rate is without energy tax; ZEPHYR adds it itself (from the tariff table, including the change of 2027). ZEPHYR takes the VAT out with the rate of that day.\"},\"tariff_fixed_supply_offpeak\":{\"label\":\"Off-peak rate (incl. VAT)\",\"help\":\"Optional: per kWh in off-peak hours. Empty = single rate.\",\"more\":\"Off-peak hours: see the field Off-peak hours.\"},\"tariff_offpeak_from\":{\"label\":\"Off-peak hours\",\"help\":\"When the off-peak rate applies on weekdays; the weekend is always off-peak.\",\"more\":\"Most grid operators: 23:00–07:00. Some suppliers use 21:00–07:00. Public holidays do not count as off-peak.\"},\"tariff_fixed_feed_in\":{\"label\":\"Feed-in compensation\",\"help\":\"What you receive per exported kWh (outside net metering). Empty = not known yet.\",\"more\":\"Without it ZEPHYR counts export outside net metering at € 0 and asks for it. No VAT is added.\"},\"tariff_fixed_feed_in_cost\":{\"label\":\"Export costs (incl. VAT)\",\"help\":\"Optional: costs per exported kWh. Empty = 0.\",\"more\":\"If your supplier charges export costs as a fixed amount per month or per bracket, leave this field empty.\"},\"min_power_deliver\":{\"label\":\"Smallest delivering power\",\"help\":\"Optional, in W: below this the set stops delivering. Empty = the standard of the model.\",\"more\":\"A set delivers stably only above a certain power. Below it ZEPHYR stops the set instead of hovering. The standard comes from the model (2400 AC+: 50 W delivering, 100 W charging; unknown: 100 W). Lower than the floor of the model is refused.\"},\"min_power_charge\":{\"label\":\"Smallest charging power\",\"help\":\"Optional, in W: below this the set stops charging. Empty = the standard of the model.\",\"more\":\"Charging often needs more than delivering before it runs stably. The standard comes from the model (2400 AC+: 100 W). Lower than the floor of the model is refused.\"},\"min_power_restart_margin\":{\"label\":\"Restart margin\",\"help\":\"In W: after a stop the demand must be this much above the smallest power before the set starts again.\",\"more\":\"Prevents switching on and off around the smallest power. With 100 W smallest power and 50 W margin the set starts again at 150 W. 0 = no margin.\"},\"all_sets_active\":{\"label\":\"Let all sets work together\",\"help\":\"Off: one set does the work and the next joins only when it is close to its maximum. On: all sets share the work as soon as there is enough demand to give each set its smallest power.\",\"more\":\"Example with three sets, each with a smallest power of 50 W and a maximum of 800 W. Off: at 500 W one set delivers everything; only around 680 W (85 % of 800 W) does the second start, from cold (about 17 s for an 800 Plus). On: from 150 W all three work (50 W or more each), at 120 W two, below 100 W one. The upside: a peak, such as a kettle, is met at once, without waiting for a set to start. The downside: the sets run at low power more often, with a lower efficiency. With a preferred set or equal power set, this option goes first: all sets work together.\"},\"equal_power\":{\"label\":\"Equal power per set\",\"help\":\"More sets: every working set gets the same power. Equal, but never above a set's maximum: what one set cannot take goes to the other.\",\"more\":\"Normally the share follows each set's capacity and state of charge, so the sets stay level. With equal power each set gets the same; they drift apart until one reaches its limit. Example: 2000 W delivering with an 800 Plus (max 800 W) and a 1600 (max 1600 W): equal would be 1000 + 1000, it becomes 800 + 1200. Without this option the share follows capacity and state of charge (at 1000 W and equal state of charge about 330 W for the 1.92 kWh and 670 W for the 3.84 kWh).\"},\"tariff_country\":{\"label\":\"Country\",\"help\":\"The suppliers of this country.\",\"more\":\"ZEPHYR only lists suppliers of this country. Empty: the country of the chosen supplier, else the country of Home Assistant (NL when it is neither NL nor BE).\"},\"tariff_region\":{\"label\":\"Region\",\"help\":\"Flanders, Wallonia or Brussels.\",\"more\":\"In Belgium grid tariffs and levies differ per region. Only Flanders has a capacity tariff for now.\"},\"tariff_grid_area\":{\"label\":\"Grid area\",\"help\":\"Your grid operator area.\",\"more\":\"The grid area sets the network tariffs and, in Flanders, the capacity tariff (€ per kW of your average monthly peak).\"},\"peak_shaving\":{\"label\":\"Shave the quarter peak\",\"help\":\"Keeps your quarter import under the target peak (capacity tariff).\",\"more\":\"Flanders bills the average of your last 12 monthly peaks; a monthly peak is your highest average import over one quarter of an hour, at least 2.5 kW. ZEPHYR counts the running quarter and lets the battery deliver more, or charge less from the grid, as soon as the quarter would end above the target. Charging from the grid always stays under the target. Only in Belgium, Flanders.\"},\"peak_target_kw\":{\"label\":\"Target peak\",\"help\":\"Empty: the month peak so far.\",\"more\":\"Automatic (empty): the highest of 2.5 kW and the peak of this month so far. ZEPHYR then only avoids a new, higher monthly peak. A fixed target (e.g. 3.5 kW) holds the whole month; lower than 2.5 kW brings nothing.\"},\"peak_reserve_kwh\":{\"label\":\"Reserve for peaks\",\"help\":\"Empty: 2 kWh per set.\",\"more\":\"The planner keeps this charge for peaks, on top of the buffer, so there is charge left in the evening to shave a quarter. Automatic (empty): 2 kWh per set, at most 30 % of the usable charge (the backtest on Flemish meter data). 0 = no reserve; the planner then only weighs a new monthly peak in euros.\"},\"peak_month_entity\":{\"label\":\"Month peak of the meter\",\"help\":\"Optional: the meter's peak of this month.\",\"more\":\"A Belgian meter reports the peak of this month (1-0:1.6.0); DSMR and HomeWizard show it as a sensor. ZEPHYR then starts from the meter's peak, also after a restart. Without it ZEPHYR counts the peak itself.\"},\"preferred_set\":{\"label\":\"Preferred set\",\"help\":\"This set does the work when one set is enough: it delivers first and charges first. When it is empty, full or at its maximum, the next one takes over. None = by state of charge (emptiest charges first, fullest delivers first).\",\"more\":\"Above the preferred set's power, the next set joins within a few seconds. The preference goes before the measured efficiency. A set coming back after empty, full or calibrating takes over only with some margin, so the sets do not keep swapping (every swap is a start). Example: 1600 AC+ (preferred) and 800 Plus, 350 W at night: the 1600 delivers alone until it reaches its minimum; then the 800 Plus takes over. 900 W of sun in the day: the 1600 charges alone; above 1600 W the 800 Plus joins within a few seconds.\"},\"price_all_in\":{\"label\":\"This source is already all-in\",\"help\":\"On: the price sensor already includes VAT, energy tax and markup. ZEPHYR converts it back to the market price and counts nothing twice.\",\"more\":\"Only for a Nord Pool or ENTSO-E sensor that already includes VAT or a markup. A bare sensor is better (VAT 0, additional costs 0). With this option ZEPHYR converts the price back with your supplier's tariff table: the import price is then exactly the sensor price. If the markup in your sensor differs from your supplier's, the export price differs slightly. Not for your supplier's own sensor (Tibber, Zonneplan …): choose your supplier under Tariffs.\"},\"solar_shed_entities\":{\"label\":\"Solar panels on the shed\",\"help\":\"The inverters whose panels lie on the shed; the rest lie on the roof.\",\"more\":\"Choose this per inverter in the list Solar power: Roof or Shed. The house picture then shows the power in the right place. Panels on the Zendure set itself are always shown at the shed.\"},\"curtail_switch_off\":{\"label\":\"Inverters may be switched off\",\"help\":\"On: when the largest inverter cannot take away the surplus anymore, ZEPHYR switches the smallest inverters off one by one, and on again when the house starts to import. Off: ZEPHYR only limits.\",\"more\":\"Whether you have 1 or 4 inverters: this is one knob for all. At least 5 minutes between two changes per inverter.\"}},\"restarting\":\"ZEPHYR is restarting with the new settings…\",\"pending\":\"{n} changes not saved yet · ZEPHYR restarts briefly\",\"pending_one\":\"1 change not saved yet · ZEPHYR restarts briefly\",\"cancel\":\"Cancel\",\"save_restart\":\"Save and restart\",\"saving\":\"Saving…\",\"saved\":\"saved\",\"not_saved\":\"not saved\",\"reset\":\"Restore standard\",\"clear\":\"Clear\",\"remove\":\"Remove\",\"choose_entity\":\"Choose or type an entity\",\"actions\":{\"heating\":\"running\",\"cooling\":\"running\",\"drying\":\"running\",\"fan\":\"running\",\"preheating\":\"running\",\"defrosting\":\"defrosting\",\"idle\":\"idle\",\"off\":\"off\"},\"errors\":{\"out_of_range\":\"Outside the limits.\",\"off_step\":\"Does not fit the step size.\",\"draft_refused\":\"Not saved. {fields}\",\"not_a_number\":\"Not a number.\",\"not_a_bool\":\"Invalid value.\",\"required\":\"May not be empty.\",\"unknown_choice\":\"Unknown choice.\",\"choose_one\":\"Choose at least one.\",\"below_model_floor\":\"Lower than this model reaches stably.\",\"not_an_entity\":\"This kind of entity does not fit here.\",\"entity_missing\":\"Entity not found.\",\"unknown_key\":\"Unknown setting.\",\"p1_missing\":\"Choose a P1 sensor.\",\"p1_pair_incomplete\":\"Choose both the import and the export sensor.\",\"p1_pair_same\":\"Import and export must be two different sensors.\",\"excluded_needs_counter\":\"The climate entity only works together with the air conditioner's energy counter. Choose the counter or clear the climate entity.\",\"failed\":\"Saving failed. Please try again.\",\"range\":\"Choose a value from {min} to {max}{unit}.\",\"entity_domain\":\"This field expects a {domain} entity\",\"wrong_country\":\"This supplier is not in the chosen country.\",\"wrong_region\":\"This grid area is not in the chosen region.\",\"supplier_all_in\":\"This is your supplier's all-in price. ZEPHYR needs the bare market price (Nord Pool, ENTSO-E or EnergyZero) and calculates your supplier's price itself. Choose a market source, and your supplier under Tariffs.\"},\"vac_active\":\"On vacation\",\"vac_home\":\"At home\",\"vac_off\":\"The planner uses the normal use.\",\"vac_until\":\"Until {until}. Until then the planner uses the use while away and charges in time for the return.\",\"vac_open\":\"Without an end date; switch it off when you are back.\",\"vac_auto\":\"On by itself since {since}: nobody has been home for 24 hours (option below). Goes off as soon as someone comes home.\",\"vac_until_label\":\"Back on\",\"vac_start\":\"Start vacation\",\"vac_stop\":\"End vacation\",\"vac_help\":\"During a vacation the planner uses the standby use and learns it apart; the normal use profile stays clean. An end date is optional.\",\"house_note\":\"When you usually run your appliances. One tap under Prices and plan lets ZEPHYR pick the cheapest start within this window. Changing the window reloads ZEPHYR briefly.\",\"house_floor_scheme\":\"only with the house picture; kept\",\"house_floor\":\"Floor\",\"save\":\"Save\",\"discard\":\"Cancel\",\"floors\":{\"attic\":\"Attic\",\"first\":\"First floor\",\"ground\":\"Ground floor\",\"shed\":\"Shed\",\"outside\":\"Outside\"},\"appl_learned\":\"learned from {n} runs\",\"appl_default\":\"standard profile\",\"appl_airco\":\"not from the battery (Large consumers)\",\"appl_from\":\"Not before\",\"appl_until\":\"Done by\",\"appl_parts\":\"Parts of the day\",\"parts\":{\"morning\":\"Morning\",\"afternoon\":\"Afternoon\",\"evening\":\"Evening\",\"night\":\"Night\"},\"part_hours\":{\"morning\":\"6–12 h\",\"afternoon\":\"12–18 h\",\"evening\":\"18–24 h\",\"night\":\"0–6 h\"},\"appl_shown\":\"Show on Power\",\"appl_after\":\"Always after the washing\",\"appl_after_help\":\"plan the dryer along (once, after the last wash) when you plan the washing\",\"sections\":{\"meter\":\"Meter\",\"prices\":\"Prices\",\"solar\":\"Solar\",\"counters\":\"Counters\",\"plan\":\"Plan\",\"curtail\":\"Curtail\",\"solar_charge\":\"Charging from solar\"},\"group_sub\":{\"battery\":\"sets, min, max, calibration\",\"tariffs\":\"supplier, margins, fixed costs\",\"corrections\":\"heat pump, air conditioner, charge point, Quooker\",\"vacation\":\"nobody home\",\"house\":\"picture, floors, appliances\",\"testing\":\"live after restart\"},\"sets_one\":\"Set\",\"sets_many\":\"Sets\",\"sets_sub\":\"name and phase\",\"sets_unknown\":\"Phase unknown for {sets}: ZEPHYR then assumes the worst case.\",\"phase_box\":\"Power per phase\",\"phase_box_sub\":\"optional · for the diagnostics and recognising each set's phase\",\"phase_import\":\"Import\",\"phase_export\":\"Export\",\"phase_power\":\"Power\",\"table_from\":\"from the table\",\"table_own\":\"own amount\",\"table_source\":\"source: {source}\",\"table_checked\":\"checked {date}\",\"table_published\":\"published {value} incl. VAT\",\"table_value\":\"table: {value}\",\"table_unpublished\":\"Not published by {supplier}\",\"table_missing_export\":\"Fill in your sell fee (contract confirmation or annual statement). Until then ZEPHYR values export at the bare market price.\",\"table_missing_certificates\":\"Fill in the green power and CHP contribution. {supplier} lists it on the tariff card, usually around 1.5 c€/kWh. Until you do, your import price is a bit low.\",\"table_missing_fee\":\"{supplier} publishes no fixed fee in the table: the fixed costs per month only hold data management. Fill in Fixed per month.\",\"target_box\":\"Grid target\",\"target_box_sub\":\"What the battery aims for. + = import, − = export.\",\"target_dir\":{\"import\":\"{w} W import\",\"export\":\"{w} W export\",\"zero\":\"0 W\"},\"target_crossed\":\"The charge target is above the deliver target. That works, but the battery may switch between charging and delivering more often.\",\"target_more\":{\"t1\":\"Default: delivering +5 W, charging −30 W. That gives the least import and export.\",\"t2\":\"Some meters misbehave when they often switch between import and export. Then pick a positive number for both (e.g. +25 W). The meter stays on the import side. That costs some extra import: at +25 W about 0.025 kWh per hour the battery delivers or charges.\",\"t3\":\"Charge target above 0: the battery then charges that many watts from the grid.\",\"t4\":\"Switching per season can be done with an HA automation on the entities Grid target while delivering and Grid target while charging.\",\"t5\":\"With a negative feed-in price ZEPHYR never exports, not even when the deliver target is negative.\"},\"target_slow\":\"Your meter reports every {s} s (DSMR 4 or older): some of those meters handle switching between import and export badly.\",\"target_fast\":\"Your meter is fast enough; you can set this back to the default.\",\"section_sub\":{\"solar_charge\":\"ZEPHYR only charges from solar once the surplus has been large enough for a while, and only stops once you have been importing for a while. So the battery switches on and off less often: that spares the relay, and a small surplus earns little anyway.\"},\"solar_below_min\":\"Below the minimum power ({w} W) the battery still starts only at the minimum.\",\"auto\":\"automatic\",\"auto_sets\":\"Automatic: {w} ({build}, as the sets report).\",\"auto_set\":\"Automatic: {w}, as the set reports.\",\"auto_own\":\"Own maximum; automatic would be {w}.\",\"auto_above\":\"Higher than the sets allow; ZEPHYR uses {w}.\",\"auto_fuse_1\":\"Automatic: {a} A, the usual fuse with 1 phase.\",\"auto_fuse_3\":\"Automatic: {a} A per phase, the usual fuse with 3 phases.\",\"grid_import_tip\":\"Recommended with a charge point or heat pump.\",\"fixed_note\":\"Fixed or variable contract: fill in the amounts per kWh from your tariff sheet, incl. VAT. Energy tax, VAT and net metering come from the tariff table; the market price does not count.\",\"appl_base_load\":\"This appliance is always on; it is already part of the base use.\",\"switched_own\":\"Switched to own tariffs: the amounts of {supplier} are filled in, with your change. Adjust what you like; Cancel undoes it.\",\"supplier_note_kept\":\"With a supplier the amounts from the tariff table apply ({source}). Fill in an amount yourself and you switch to own tariffs; your own amounts are kept there.\",\"p1_on_change\":\"Your P1 sensor only reports when the value changes. ZEPHYR works around it, but a sensor that reports every telegram is better. With the DSMR integration these are often the power sensors for import and export (Power consumption and Power production).\",\"auto_group_fuse\":\"Automatic: {a} A (more than one set).\",\"src_loading\":\"Looking for price sources…\",\"src_recommended\":\"Recommended\",\"src_quarter\":\"per quarter\",\"src_hour\":\"per hour\",\"src_other\":\"Other sensor…\",\"src_hour_tip\":\"Set the integration to quarter-hour prices if it can.\",\"src_not_bare\":\"The chosen price sensor is not bare ({label}): ZEPHYR adds markup, tax and VAT itself.\",\"src_use\":\"Use {name}\",\"src\":{\"bare\":\"bare price\",\"vat\":\"with VAT\",\"markup\":\"with markup or tax\",\"cents\":\"in cents\",\"different\":\"differs from EnergyZero\",\"unknown\":\"cannot be checked yet\",\"not_supported_yet\":\"not supported yet\",\"supplier_all_in\":\"supplier price, all-in\",\"currency\":\"not in euro\"},\"src_change\":\"Choose another source ({n} found)\",\"grid_area_region_first\":\"Choose the region first.\",\"grid_area_pick\":\"Choose your grid area\",\"supplier_search\":\"Search or choose a supplier\",\"supplier_popular\":\"Well known\",\"supplier_all\":\"All suppliers (A–Z) · {n}\",\"supplier_none\":\"No supplier found.\",\"contract_kind\":{\"dynamic\":\"dynamic\",\"fixed\":\"fixed\",\"variable\":\"variable\"},\"capacity_tariff\":\"Capacity tariff: € {eur} per kW per year, at least {min} kW.\",\"capacity_tariff_excl\":\"Capacity tariff: € {eur} per kW per year excl. VAT, at least {min} kW.\",\"supplier_unsupported\":\"ZEPHYR does not compute a fixed or variable contract in Belgium yet. Choose a dynamic supplier or Own tariffs.\",\"supplier_values_missing\":\"The tariff table has no amounts for this supplier yet. For now choose Own tariffs.\",\"grid_area_needed\":\"Choose your grid area: without it ZEPHYR computes no Belgian prices.\",\"own_value\":\"Own value\",\"back_table\":\"back to the table ({value})\",\"back_auto\":\"back to automatic ({value})\",\"back_default\":\"back to the standard ({value})\",\"preferred_none\":\"None (by state of charge)\",\"preferred_overruled\":\"On: this takes precedence over the preferred set.\",\"src_replaced\":\"Your price source was your supplier's all-in price ({from}). That counts taxes twice and has no prices ahead; ZEPHYR now uses {to}.\",\"src_replaced_none\":\"Your supplier's all-in price ({from}) is no source, and ZEPHYR found no market price. Choose Nord Pool, ENTSO-e or EnergyZero; until then ZEPHYR makes no plan.\",\"src_choose_other\":\"Choose another source\",\"src_bare_how\":\"How to make a bare sensor\",\"src_bare_steps\":\"Nord Pool (Marketplace): add the integration once more, or open its options, and set VAT to 0 and additional costs to {{ 0.0 }}. ENTSO-e: VAT 0 and no price template. Then choose that new sensor here.\",\"src_or_all_in\":\"Or switch on This source is all-in already below: ZEPHYR then works the price back and counts nothing twice.\",\"solar_where\":\"Where are these panels?\",\"solar_where_roof\":\"Roof\",\"solar_where_shed\":\"Shed\",\"inverters\":{\"title\":\"Solar panels and inverters\",\"how\":\"At a negative export price the largest inverter with a limit regulates finely. If that is not enough and inverters may switch off, the others go off, smallest first. Once the price is positive again, ZEPHYR puts everything back.\",\"count_set\":\"{n} set\",\"count_sets\":\"{n} sets\",\"count_one\":\"1 inverter\",\"count\":\"{n} inverters\",\"set\":\"Zendure set\",\"set_panels\":\"{set} (own panels)\",\"set_hint\":\"ZEPHYR handles this itself through the set: the panels charge the battery and feed the house, nothing goes to the grid. Nothing to set.\",\"roles\":{\"regulator\":\"regulates finely\",\"unit\":\"goes off when needed\",\"export_limit\":\"blocks export\",\"set\":\"does not export\"},\"name\":\"Name\",\"name_n\":\"Inverter {n}\",\"kind\":\"Kind\",\"kinds\":{\"limit\":\"Limit (%)\",\"switch\":\"On/off\",\"export_limit\":\"Export limiter\"},\"entity\":\"Entity\",\"kind_hint\":{\"limit\":\"Number entity in %, e.g. Active power limit of SolarEdge.\",\"switch\":\"Switch: on = produces, off = curtailed.\",\"export_limit\":\"Switch: on = no export. A switch set up earlier is here.\"},\"rated\":\"Rated power\",\"rated_optional\":\"optional\",\"add\":\"Add inverter\",\"errors\":{\"required\":\"Required.\",\"not_number\":\"Choose a number entity (number.…).\",\"not_switch\":\"Choose a switch (switch.…).\",\"not_found\":\"This entity does not exist in HA.\",\"bad_number\":\"Enter a power in W.\"}},\"appl_name\":\"Name\",\"appl_name_hint\":\"No name of its own yet ({id}). Change it and save.\",\"appl_name_empty\":\"Give it a name.\",\"appl_name_long\":\"At most 40 characters.\",\"appl_name_taken\":\"This name is already in use.\",\"appl_which\":\"Appliances are programmes ZEPHYR plans at the cheapest moment: dishwasher, washing machine, dryer. Something forecast on its own or not fed by the battery (air conditioner, heat pump, charger, Quooker) belongs under Large consumers. Put a plug under one of the two.\",\"appl_add\":\"Add appliance\",\"appl_remove\":\"Remove\",\"appl_remove_ask\":\"Remove? The learned programmes are lost.\"}"),
		airco: {
			blocked: "{name} {kw} · not from the battery",
			blocked_unknown: "Air conditioner · not from the battery",
			kept_off: "({kw} kept off the battery now)",
			allowed: "Air conditioner {mode} · may use the battery",
			estimate: "estimate",
			estimate_more: "Estimated from the air conditioner's energy counter (steps of {kwh} kWh). Between two steps the estimate drops by itself; ZEPHYR sees a stop at once from the climate entity.",
			blocked_many: "{who} {kw} · not from the battery",
			blocked_many_unknown: "{who} · not from the battery",
			nth: "Airco {n}",
			blocked_on: "{name} on · not from the battery",
			on_pending: "on · estimate follows",
			on: "on",
			pending: "estimate follows",
			pending_more: "The power follows at the first step of the energy counter (usually within 15 minutes after a restart)."
		},
		control: {
			mode: "Mode",
			live_title: "Turn on live control",
			live_text: "ZEPHYR will really control the battery. You can always turn it off with the same button.",
			live_blocked: "Live control is not possible now:",
			live_start: "Control live",
			cancel: "Cancel",
			failed: "Did not work: {error}",
			close: "Close",
			blocker: {
				no_p1: "No P1 sensor chosen.",
				p1_silent: "The P1 sensor is not reporting.",
				no_sets: "No sets.",
				offline: "{set} is offline.",
				serial: "{set} reports a different serial number.",
				fault: "{set} reports an error.",
				test: "A write test is running.",
				foreign: "{set} is still controlled by another system. Switch that off first; live is possible 5 minutes after it stopped.",
				elsewhere: "{set} is also in {integration}. Remove the set there or disable that integration; then live is possible."
			}
		},
		diag: {
			title: "Diagnostics",
			intro: "For an issue on GitHub or help on the forum: download the diagnostics. Serial numbers and IP addresses are left out; your entity names are included.",
			download: "Download diagnostics",
			export: "Download cost log",
			busy: "Working…",
			exported: "{path} downloaded ({rows} quarters).",
			failed: "Did not work: {error}",
			counters: "Writes, last 24 hours",
			set: "Set",
			ram: "Power",
			flash: "Flash",
			relay: "Relay (sent)",
			failed_col: "Failed",
			counters_note: "Power commands go to working memory; standby and charge limits to flash (as few as possible). Relay counts the switches between delivering, charging and off.",
			last_error: "Last error: {error}",
			no_sets: "No sets.",
			events: "Events",
			refresh: "Refresh",
			no_events: "No events since the last start.",
			kind: {
				control: "Control",
				mode: "Mode",
				live: "Live",
				airco: "Off the battery",
				write: "Flash",
				warning: "Warning"
			},
			event: {
				reason_code: "Reason: {code}",
				mode: "Mode: {mode}",
				live: "Live control on",
				shadow: "Live control off (shadow mode)",
				test: "Write test {power} W",
				test_end: "Write test finished",
				second_controller: "Something else controls the set too (second controller)",
				smartmode_reverted: "{set}: fell back to its own control {count}× in an hour",
				excluded_on: "{name} outside the battery: {kw}",
				excluded_off: "{name} no longer outside the battery",
				flash: "{set}: {cause} written to flash",
				max_limit: "{set}: {parts} W (not by ZEPHYR)",
				max_limit_blocked: "{set}: {parts} W (blocked, not by ZEPHYR)",
				max_charge: "max charge {from} → {to}",
				max_deliver: "deliver {from} → {to}",
				packs: "{set}: {from} → {to} packs, {kwh_from} → {kwh_to} kWh",
				excluded_many: "{n} consumers"
			},
			cause: {
				standby: "standby",
				soc_limits: "charge limits",
				test: "write test",
				grid_reverse: "export block"
			},
			counters_shadow: "Commands, last 24 hours (shadow)",
			shadow_counts: "Shadow mode: counted what ZEPHYR would send. Nothing was written to the set; Failed only counts real writes.",
			profile: "Use profile",
			workday: "Workday",
			weekend: "Weekend",
			profile_source: "Learned use per hour that the planner works with. Source: {source}.",
			profile_total: "House per day: {kwh} kWh",
			profile_airco: "air con {kwh} kWh (not from the battery)",
			profile_house: "House (without air con)",
			profile_airco_legend: "Large consumers",
			profile_learned: "not learned yet ({n} of 24 are): the planner uses the mean there, {mean} kWh per hour",
			profile_hour: "{hour}:00 · house {house} kWh · air con {airco} kWh · measured {n}×",
			profile_empty_workday: "No workdays learned yet. Until then the planner uses the mean for every hour ({mean} kWh).",
			profile_empty_weekend: "No weekend days learned yet. Until then the planner uses the mean for every hour on Saturday and Sunday ({mean} kWh).",
			check_title: "Plan against reality",
			check_intro: "What the plan of the evening before expected, next to what happened. Last {n} whole days; only quarters that had a plan.",
			check_none: "No whole day with a plan from the day before yet. This fills from tomorrow.",
			check_expected: "Expected",
			check_actual: "Measured",
			check_diff: "Difference",
			check_daily: "Mean miss per day",
			check_per_day: "Per day: {metric}",
			check_partial: "{n} of {of} quarters with a plan",
			m_load: "House use",
			m_solar: "Solar",
			m_import: "Import",
			m_export: "Export",
			m_cost: "Cost",
			energy_title: "Energy counters",
			energy_sub: "ZEPHYR's own counters per set (kWh since the start), with what was filled in after a gap",
			energy_charged: "Charged",
			energy_discharged: "Delivered",
			energy_solar: "Solar",
			energy_estimated: "Estimated",
			energy_failed: "Failed reads",
			energy_total: "Total",
			energy_open: "Set unreachable since {since}: filled in once it is back.",
			energy_open_restart: "Restart since {since}: filled in at the first report.",
			energy_gaps: "Latest gaps",
			energy_no_gaps: "No gaps: the counters ran without a break.",
			energy_m_none: "nothing to fill in",
			energy_m_interpolate: "interpolated",
			energy_m_soc: "from the state of charge",
			energy_restart: "restart",
			energy_nothing: "0 kWh",
			energy_note: "Estimated = filled in after a gap (interpolated for short gaps, else from the change in state of charge). Failed reads count since ZEPHYR started.",
			peaks_title: "Short peaks",
			peaks_line: "Short peaks from the grid: today {today} ({n}×), on average {mean} per day",
			peaks_info: "ZEPHYR does not follow sudden rises of more than 800 W (like a boiling-water tap) for the first 10 s. That saves writes and back-and-forth; this energy comes from the grid.",
			peaks_bars: "Short peaks per day, last 14 days",
			peaks_note: "After a restart of HA this series starts again.",
			appl_title: "Appliance profiles",
			appl_empty: "No appliances yet. Add them in Devices & services → ZEPHYR → Add appliance.",
			appl_learned: "learned from {n} runs",
			appl_default: "standard profile",
			appl_per_run: "{kwh} and {time} per run",
			appl_plug: "with plug",
			appl_noplug: "without plug",
			appl_running: "Running now",
			appl_chart: "Power per minute of a run, up to {max} W",
			appl_max: "max {w} W",
			kind_washer: "washing machine",
			kind_dryer: "dryer",
			kind_dishwasher: "dishwasher",
			kind_other: "other",
			sec_planner: "Planner",
			sec_measure: "Measurement and set",
			sec_log: "Log",
			energy_gaps_all: "Show all {n} gaps",
			energy_gaps_less: "Show fewer",
			relay_days: "Relay per day · {set}",
			day: "Day",
			relay_total: "Total (set)",
			relay_total_tip: "what the set itself reported (acStatus, else packState)",
			cause_start: "Start",
			cause_stop: "Stop",
			cause_direction: "Direction",
			cause_standby: "Standby",
			cause_set: "Set itself",
			cause_start_tip: "idle → charging or delivering",
			cause_stop_tip: "to 0 W",
			cause_direction_tip: "charging ↔ delivering",
			cause_standby_tip: "to standby",
			cause_set_tip: "what the set did itself, e.g. full",
			relay_mismatch: "On this day the set's relay switched {n} times or more, far more than ZEPHYR asked. That wears the relay.",
			appl_base_load: "This appliance is always on; it is already part of the base use.",
			run_start: "Start",
			run_minutes: "Duration",
			run_peak: "Peak",
			run_counts: "Counts",
			run_counted: "counts",
			run_not_counted: "does not count",
			run_reason_too_small: "too little energy for a run of this kind of appliance",
			run_reason_no_heating: "no heating element seen (≥ 1,000 W)",
			run_reason_other: "not a run of this kind of appliance",
			runs_all: "all {n} runs",
			runs_less: "fewer runs",
			appl_base_w: "Base of the plug: {w}",
			appl_kind_more: "More about what counts as a run",
			appl_kind_tip: "Dishwasher, washing machine and condenser dryer: a run only counts with a heating element and enough energy. A heat-pump dryer needs no element.",
			run_merged: "{n} merged",
			exec_all: "Show all {n} days",
			exec_title: "Execution per day",
			exec_quarters: "{n} quarters",
			exec_missed: "{n} not carried out",
			exec_min: "{n} min",
			exec_twin: "against the shadow",
			exec_twin_tip: "Compared with what ZEPHYR would have done (shadow).",
			exec_why: {
				full: "full",
				empty: "empty",
				idle_small: "small demand",
				switching: "switching",
				standby_mode: "standby",
				no_set: "no set",
				blocked: "blocked",
				temperature: "temperature",
				calibrating: "calibration",
				p1_lost: "no P1",
				p1_stale: "P1 not fresh",
				p1_missing: "no P1",
				p1_too_slow: "P1 too slow",
				p1_probe: "P1 test",
				p1_hold_fixed: "P1 silent: held",
				plan_charge_wait: "waiting",
				delivering: "delivering",
				charging_solar: "solar charging",
				charging_solar_skipped: "too little solar",
				not_expensive: "not expensive",
				no_prices: "no prices",
				recharge_min: "recharging",
				fast_charge: "fast charging",
				fast_discharge: "fast discharging",
				plan_hold: "holding",
				plan_charge: "charging",
				plan_export: "exporting",
				pulsing_load: "pulsing load",
				keep_awake: "staying awake",
				peak_shaving: "quarter peak",
				peak_exceeded: "peak exceeded",
				plan_hold_export: "holding",
				reserve_charge: "reserve"
			},
			exec_changed: "Plan adjusted: {n} quarters different from the day plan",
			changed_by: "by {why}",
			changed_why: {
				settings: "setting",
				prices: "new prices",
				forecast: "solar forecast",
				start: "restart",
				replan: "recalculation"
			},
			cons_title: "Large consumers: expected and measured",
			cons_intro: "Consumers on the outdoor temperature: what ZEPHYR expected for the day against what the counters measured.",
			cons_days: "{n} days",
			cons_per_day: "Per day",
			cons_row: "expected {exp}, measured {act}",
			cons_dd: "{n} degree days"
		},
		savings: {
			title: "Savings from the battery",
			period: "Period",
			p_today: "Today",
			p_week: "This week",
			p_month: "This month",
			p_year: "This year",
			saved: "saved",
			lost: "lost",
			without: "Without battery",
			no_data: "No data for this period yet.",
			incomplete: "{n} of {total} quarters without data; the amounts are then too low.",
			solar_partial: "Solar over {n} of {total} quarters.",
			days_title: "Per day, last 30 days",
			days_total: "Together {amount} over {n} days.",
			unknown: "unknown",
			day_incomplete: "incomplete",
			leg_win: "Saved",
			leg_loss: "Lost",
			leg_part: "Day incomplete",
			split_title: "Where it comes from, {period}",
			solar_part: "Solar kept",
			solar_part_help: "Solar that went into the battery during the day and fed the house in the evening or night, instead of being exported at a lower price.",
			trade_part: "Price difference",
			trade_part_help: "Charging from the grid when power is cheap and delivering when it is expensive. After losses; can be negative when the difference was too small.",
			charged: "charged",
			delivered: "delivered",
			per_kwh: "saved per delivered kWh",
			notes_title: "What counts",
			note_compare: "Comparison: the same house and the same solar, once with and once without the battery, with your own tariffs per quarter.",
			note_fixed: "Fixed costs (standing charge, grid operator) are the same with and without the battery and do not count.",
			note_saldering: "Net metering runs until {date}; until then exporting is worth almost as much as importing, and keeping solar earns less.",
			note_since: "The cost log runs since {date}; nothing is known before that.",
			ps_today: "Today",
			ps_week: "Week",
			ps_month: "Month",
			ps_year: "Year",
			note_hourly: "Days before {date} were worked out afterwards from HA's hourly statistics, with the same method but per hour instead of per quarter: a little less precise.",
			day_hourly: "worked out per hour",
			leg_hourly: "Worked out per hour",
			optional: "optional",
			choose_entity: "Choose or type an entity",
			bf_title: "Work out earlier days",
			bf_intro: "The cost log measures since {date}. For the days before, ZEPHYR works out the savings from Home Assistant's hourly statistics: your P1 counters (from Settings), the battery's charge and discharge counters, solar and price.",
			bf_first: "From",
			bf_charge: "Battery charged (energy counter, kWh)",
			bf_discharge: "Battery delivered (energy counter, kWh)",
			bf_solar: "Solar (energy counter)",
			bf_price: "Price",
			bf_help: "Choose the set's counters from the period before ZEPHYR, for example those of the previous integration. Hours without a counter reading do not count; hours without a price get no amount. Working out again replaces the previous run.",
			bf_run: "Work out",
			bf_busy: "Working…",
			bf_clear: "Remove worked-out days ({n})",
			bf_done: "{n} days worked out ({first} – {last}). {skipped} hours without a counter reading, {unpriced} hours without a price.",
			bf_nothing: "No days to work out in this period.",
			bf_removed: "{n} worked-out days removed.",
			bf_err_no_counters: "First choose the P1 counters for import and export in Settings → Sources.",
			bf_err_no_battery_counters: "Choose the battery's charge and discharge counters.",
			bf_err_entity_missing: "Not found: {entities}.",
			bf_err_bad_date: "Invalid date.",
			bf_err_no_connection: "No connection with Home Assistant.",
			bf_price_ez: "EnergyZero (Dutch market price per hour, fetched)",
			bf_price_sensor: "A sensor with statistics in HA",
			bf_price_pick: "Price sensor",
			bf_ez_failed: "EnergyZero gave no prices for {n} day(s); try again later.",
			title_solar: "Savings from solar and battery",
			without_both: "Without solar and battery",
			sun_group: "Solar",
			sun_direct: "Solar used directly",
			sun_direct_help: "solar the house used straight away, instead of buying power.",
			sun_export: "Solar exported",
			sun_export_help: "Solar that went to the grid; until 2027 worth almost as much as import, plus a 10 % bonus by day.",
			sun_bonus: "Of which solar bonus {euro}.",
			sun_after_saldering: "From 1-1-2027 export only earns the market price + margin + bonus.",
			battery_group: "Battery",
			sun_total: "solar",
			self_consumption: "used yourself",
			note_solar: "Solar = what you would have paid more without solar panels: direct use at the buy price and export at the export price.",
			battery_only: "Battery only",
			day_split: "solar {sun}, battery {bat}",
			day_estimated: "partly estimated",
			leg_sun: "Solar",
			leg_estimated: "Partly estimated",
			bf_soc: "Battery state of charge (%)",
			bf_warn_pv: "Note: these counters belong to another Zendure integration and include the panels on the set; in summer that solar then counts as battery.",
			cost_today: "Cost today",
			cost_week: "Cost this week",
			cost_month: "Cost this month",
			cost_year: "Cost this year",
			p_yesterday: "Yesterday",
			ps_yesterday: "Yest.",
			no_yesterday: "No full day yet",
			yesterday_short: "Yesterday has only {n} quarters in the log (for instance because HA was off); the amounts are too low then.",
			cost_yesterday: "Cost yesterday"
		},
		flow: {
			title: "Now",
			solar: "Solar",
			house: "House",
			airco: "of which air con {w}",
			none: "none",
			balanced: "at zero",
			shadow_chip: "Shadow",
			s_idle: "Hardly any power is flowing now.",
			s_solar_house: "solar {w} to the house",
			s_solar_battery: "solar {w} to the battery",
			s_export: "{w} export",
			s_grid_house: "grid {w} to the house",
			s_grid_battery: "grid {w} to the battery",
			s_battery_house: "battery {w} to the house",
			grid: "Grid",
			grid_in: "Import",
			grid_out: "Export",
			charging: "Battery charging",
			delivering: "Battery delivering",
			battery: "Battery",
			estimated: "estimated",
			curtailed: "Curtailed to {pct} %",
			inverter_off: "Inverter off",
			export_blocked: "Export blocked"
		},
		stroom: {
			zero_title: "Zero on the meter today",
			zero_sub: "Time the meter stayed within ±{band} W of its target while ZEPHYR was steering",
			zero_empty: "ZEPHYR has not steered to zero yet today.",
			zero_shadow: "ZEPHYR is not steering (shadow): no score.",
			zero_good: "good · goal {goal}",
			zero_low: "below the goal of {goal}",
			zero_in: "within ±{band} W",
			zero_import: "import",
			zero_export: "export",
			zero_idle: "not at zero (charging, holding, shadow)",
			zero_strip: "Per 5 minutes: within the band, import, export or not at zero",
			zero_imported: "Imported while steering",
			zero_exported: "Exported while steering",
			zero_mean: "Mean deviation",
			routes_title: "Energy per route today",
			routes_sub: "Where the power came from and went, 00:00–{until} (estimated per quarter)",
			routes_none: "No closed quarter yet today.",
			src_solar: "Solar",
			src_grid: "Grid",
			src_battery: "Battery",
			to_house: "house",
			to_battery: "battery",
			to_grid: "grid",
			self_use: "Solar used yourself",
			own_source: "House from own sources",
			grid_battery_price: "Grid → battery, avg price",
			airco_title: "Air con today",
			airco_sub: "Counts in the house, but the battery does not feed it",
			airco_share: "{share} of the house use",
			airco_fed: "Fed by",
			airco_cost: "Air con power from the grid",
			airco_price: "Avg price",
			reg_title: "Regulation · last 10 minutes",
			reg_sub: "Whether ZEPHYR corrects fast enough and the battery does what it is asked",
			reg_empty: "No samples since the start yet.",
			reg_p1: "P1 against target (import +)",
			reg_battery: "Battery (+ charging, − delivering)",
			reg_ago: "−{m} min",
			reg_now: "now",
			reg_dev: "P1 against target",
			reg_sp: "asked of the battery",
			reg_bat: "battery actual",
			reg_idle: "not at zero",
			reg_shadow: "shadow: ZEPHYR is not steering",
			reg_recovery: "Recovery after a peak (median)",
			reg_seconds: "{s} s",
			reg_follow: "Battery follows, avg difference",
			reg_peaks: "Peaks > 150 W",
			devices_title: "Consumers today",
			devices_sub: "Per appliance with its own plug or meter (kWh, 00:00–now)",
			rest: "Rest of the house",
			airco_not_battery: "Not from the battery",
			airco_fed_line: "solar {solar} · grid {grid}",
			house_total: "House total",
			devices_hint: "Add appliances with a smart plug via Devices & services → ZEPHYR → Add appliance.",
			kind_airco: "Air con",
			kind_washer: "Washing machine",
			kind_dishwasher: "Dishwasher",
			kind_dryer_heat_pump: "Dryer",
			kind_dryer_condenser: "Dryer",
			kind_other: "Appliance",
			devices_all: "Show all {n} consumers",
			devices_less: "Show fewer",
			airco_not_battery_many: "Not from the battery",
			incomplete: "incomplete",
			incomplete_tip: "Today has quarters from before the air conditioner use was measured; this number is too low.",
			airco_blocked_at: "blocked at: {modes}",
			idle_small: "Quiet by small demand (24 h)",
			idle_small_v: "{d}, {kwh} from the grid, {n}×",
			hm: "{h} h {m} min",
			min: "{n} min",
			one_meter: "one meter",
			unit_heating: "{name} heating",
			unit_cooling: "{name} cooling",
			unit_on: "{name} on",
			unit_idle: "{name} idle",
			unit_off: "{name} off",
			kind_heat_pump: "Heat pump",
			outdoor_note: "power measured at the outdoor unit, together with {names}",
			kind_ev: "Charge point",
			kind_quooker: "Quooker",
			rename: "Change name",
			give_name: "Give it a name"
		},
		appl: {
			title: "Plan appliances",
			running: "Running now",
			today: "today",
			tomorrow: "tomorrow",
			calculating: "working out the best start…",
			tap: "Tap to plan",
			per_run: "~{euro} per run",
			start: "start",
			and: "and",
			after_wash: "after the washing",
			cheaper: "{euro} cheaper than now",
			tap_plan: "Plan",
			tap_more: "Plan one more",
			tap_clear: "Clear"
		},
		house: {
			title: "Now",
			sub: "Power in and around the house",
			roof: "Solar panels (roof)",
			shed_solar: "Solar panels (shed)",
			battery: "Battery",
			charging: "Charging",
			delivering: "Delivering",
			idle: "Idle",
			ev: "Charger",
			grid: "Grid",
			import: "Import",
			export: "Export",
			rest: "Other",
			sun: "Solar",
			production: "(production)",
			charging_l: "(charging)",
			delivering_l: "(delivering)",
			idle_l: "(idle)",
			consumers: "Consumers",
			house: "(house)",
			ev_sub: "(electric car)",
			import_l: "(import)",
			export_t: "Grid → zero",
			export_l: "(export)",
			home: "House",
			total: "Total",
			rest_of: "of which other",
			to_battery: "→ battery",
			to_house: "→ house",
			to_grid: "→ grid",
			src_sun: "Sun",
			src_batt: "Battery",
			src_grid: "Grid",
			dst_house: "house",
			dst_battery: "battery",
			dst_grid: "grid",
			shed_short: "Shed",
			roof_short: "Roof",
			import_t: "Import",
			export_t2: "Export",
			grid_zero: "At zero",
			roof_box: "Solar panels roof",
			shed_box: "Solar panels shed",
			not_from_battery: "not from the battery",
			shared_meter: "shared meter",
			shared_with: "together with {name}",
			measured_shadow: "Shadow mode: measured, what really happens now. Plan → Now shows what ZEPHYR would do."
		},
		picture: {
			title: "Picture on Power",
			default: "Default house",
			own: "Own picture",
			note: "Your picture stays in your own Home Assistant. JPG, PNG or WebP; ZEPHYR scales it down before uploading.",
			pick: "Pick an item and tap the picture: first where its box goes, then where its line connects.",
			step_box: "Tap where the box of {item} goes.",
			step_point: "Tap where the line of {item} connects.",
			hide: "Hide",
			show: "Show",
			reset: "Place again",
			replace: "Other picture",
			delete: "Remove picture",
			uploading: "Uploading…",
			error: "Upload failed: {msg}",
			unplaced: "Not placed yet",
			hidden: "Hidden",
			default_sub: "3 storeys",
			alt: "Alternative house",
			alt_sub: "2 storeys",
			old: "Old house",
			old_sub: "the picture until now",
			own_sub: "upload and place",
			schema: "Diagram",
			schema_sub: "without a picture",
			schema_note: "The diagram shows sun, grid, battery and charger around the house, without a picture. Each consumer's floor is kept for when you pick a house again.",
			alt_note: "In the alternative house, what is in the Attic shows on the 1st floor; the choice per consumer is kept."
		},
		version: {
			update: "Update {latest}",
			busy: "Updating…",
			update_title: "Update ZEPHYR to {latest}?",
			update_text: "Now: {running}. Marketplace installs the new version. Home Assistant must restart afterwards; until then {running} keeps running.",
			update_do: "Update",
			notes: "What's new",
			update_other: "v{running} · update {latest}",
			restart: "Restart needed",
			restart_title: "Restart Home Assistant?",
			restart_text: "Version {installed} is installed, but {running} is still running. After a restart of Home Assistant, {installed} runs.",
			restart_do: "Restart",
			restart_other: "v{running} · restart needed"
		},
		selfuse: {
			title: "Own-use measurement",
			intro: "Measures how much the set itself uses in standby and awake at 0 W. Takes about 2 hours. Do it in the evening, without sun, with the battery between 30 and 80 %.",
			blocked: {
				mode: "Set the mode to Standby.",
				busy: "A measurement or test is already running.",
				no_sets: "No set reachable.",
				other: "Cannot start now."
			},
			to_standby: "Mode to Standby",
			per_phase: "Duration per phase",
			min: "{n} min",
			hm: "{h} h {m} min",
			total: "About {d} in total.",
			start: "Start measurement",
			again: "Measure again",
			phase_n: "Phase {n} of 2",
			phase: {
				standby: "Standby",
				awake: "Awake at 0 W"
			},
			left: "{phase} left in this phase · {total} left in total",
			started: "Started at {time}. Refreshes every 15 s.",
			set: "{n} · {when}",
			standby: "Standby: {w}",
			awake: "Awake at 0 W: {w}",
			extra_pre: "Awake costs",
			extra: "{w} extra",
			per_day: "(≈ {kwh} kWh per day)",
			packs: "Measured from the battery: {s} / {a}.",
			diverge: "The two measurements disagree; measure again.",
			attempt: "Last attempt stopped: {reason} ({when}).",
			attempt_kept: "The result above stays.",
			stop_btn: "Stop",
			stop: {
				live: "live control on",
				mode: "mode changed",
				solar: "sun",
				offline: "set offline",
				user: "stopped",
				restart: "restart",
				other: "unknown reason"
			},
			used: "Used in the plan: {w}",
			how_measured: "measured",
			how_anchors: "estimated between full batteries, {n} periods",
			how_days: "estimated from {n} whole days",
			used_none: "No estimate yet: it needs at least 3 periods between full batteries or 3 whole days.",
			show_periods: "Periods",
			show_days: "Days",
			period_row: "{h} h · {w} W",
			period_full: "between full batteries",
			period_empty: "between empty batteries",
			day_row: "{kwh} kWh in {h} h",
			recalibrated: "after calibration",
			no_data: "The measurement gave only zeros; the set does not report its own use. ZEPHYR estimates it from the energy balance.",
			how_both: "estimated from {p} periods ({a} W) and {d} days ({dw} W)",
			not_counted: "does not count",
			not_counted_first_day: "does not count: first day",
			not_counted_outlier: "does not count: outlier"
		},
		aircos: {
			title: "Large consumers",
			title_many: "Large consumers",
			sub: "ZEPHYR counts large consumers with their own counter apart from the house profile. What may not use the battery is supplied from solar or grid; ZEPHYR does not control the consumers themselves.",
			name: "Name",
			energy_entity: "Energy counter (kWh)",
			power_entity: "Power (W) or current (A)",
			voltage_entity: "Voltage (V)",
			climate_entity: "Climate entity",
			remove: "remove",
			add: "Add air conditioner",
			pending: "Air conditioners changed, not saved yet",
			kind_power: "Power (W) measured.",
			kind_current: "Power = current × voltage × power factor {pf} (learned from the counter). Empty = 230 V.",
			kind_current_new: "Power = current × voltage × power factor 0.95 (learned from the counter). Empty = 230 V.",
			kind_none: "Empty: power estimated from the counter.",
			measures_more: "This meter sees more than the counter; does it also measure other use?",
			floor_there: "Choose an air conditioner's floor at Large consumers.",
			errors: {
				required: "Choose an energy counter.",
				bad_unit: "Not W, kW, A or mA: choose a power or current sensor.",
				not_found: "Entity not found.",
				not_climate: "Choose a climate entity.",
				entity_missing: "Entity not found.",
				entity_domain: "Wrong kind of entity.",
				heating_limit: "Between {min} and {max} °C.",
				not_weather: "Choose a weather entity.",
				cooling_limit: "Between {min} and {max} °C."
			},
			temperature: "On outdoor temperature",
			temperature_hint: "Learns the use against the outdoor temperature, to forecast it.",
			heating_limit: "Heating limit",
			heating_limit_hint: "Above this outdoor temperature there is no more heating (10–22 °C).",
			outdoor_entity: "Outdoor temperature",
			learn_after_save: "ZEPHYR learns after saving, every night, from the counter and the outdoor temperature. After 10 cold days there is a forecast.",
			learned: "Learned: {a} kWh per degree day, standby {w} W",
			learned_days: "from {n} cold days",
			learning: "Still learning: {n} of {of} cold days.",
			learning_spread: "Still learning: too little difference in outdoor temperature ({n} cold days).",
			learning_no_slope: "No link with the outdoor temperature found; the use stays in the house profile.",
			yesterday: "Yesterday {exp} kWh expected, {meas} kWh measured",
			today: "today expected {kwh} kWh",
			not_in_plan_yet: "Until then the plan uses the normal house profile.",
			weather: "Weather forecast",
			weather_auto: "Automatic ({name})",
			weather_hint: "For the expected outdoor temperature, and without an own sensor also for learning.",
			yesterday_measured: "Yesterday {meas} kWh measured",
			outdoor_hint: "Empty: the temperature from the weather forecast.",
			kind: "Kind",
			kinds: {
				airco: "Air conditioner",
				heat_pump: "Heat pump",
				other: "Other",
				ev: "Charge point",
				quooker: "Quooker"
			},
			kinds_head: {
				heat_pump: "Heat pumps",
				airco: "Air conditioners",
				other: "Other",
				ev: "Charge points",
				quooker: "Quookers"
			},
			not_from_battery: "Not from the battery",
			nfb_on_airco: "Without a climate entity ZEPHYR cannot see the mode: always off the battery. Choose a climate entity to pick modes.",
			nfb_on: "Never from the battery; solar or grid supplies it.",
			nfb_off: "May use the battery; ZEPHYR only forecasts its use apart.",
			extra_counter: "Counter {n} (kWh)",
			add_counter: "add a counter",
			add_consumer: "Add a consumer",
			in_plan: "The plan uses this: more use on a cold day, less on a mild one.",
			shared_ok: "Shares the meter with {names}. ZEPHYR counts this meter once and looks at each air conditioner's own climate entity.",
			shared_differs: "Same power meter as {names}, but a different energy counter. Choose the same counter for both, otherwise ZEPHYR counts the use twice.",
			shared_take: "Use the counter of {name}",
			modes_label: "Not from the battery when",
			modes_on: "In these modes never from the battery; solar or the grid supplies it. In other modes it may run from the battery.",
			modes_none: "No mode chosen: may always run from the battery. ZEPHYR still counts and forecasts it.",
			estimate_note: "Without a power or current meter ZEPHYR estimates the power from the counter.",
			outdoor_ok: "Reports the same current as {names} (outdoor unit). ZEPHYR counts it once; the kWh stay per unit.",
			nfb_on_ev: "While the car charges the battery does not join in; sun or grid tops up.",
			kind_text_other: "Consumer",
			n_consumers: "{n} consumers",
			kind_sub_quooker: "Boiling-water tap: short bursts of about 1,600–2,200 W to keep the water hot.",
			cooling_limit: "Cooling limit",
			cooling_limit_hint: "Above this outdoor temperature it starts cooling (18–28 °C).",
			mode_heat: "Heating",
			mode_cool: "Cooling",
			learned_heat: "{a} kWh per degree day, idle {w} W",
			learned_cool: "{a} kWh per cooling degree day, idle {w} W",
			learned_days_heat: "from {n} cold days",
			learned_days_cool: "from {n} warm days",
			learning_heat: "not learned yet ({n} of {of} cold days)",
			learning_cool: "not learned yet ({n} of {of} warm days)",
			learning_spread_mode: "not learned yet: too little difference in outdoor temperature ({n} days)",
			season: {
				winter: "winter",
				spring: "spring",
				summer: "summer",
				autumn: "autumn"
			}
		},
		bill: {
			title: "Energy bill · {period}",
			sub_month: "Roughly what your electricity bill will be this month: what was used so far, an estimate for the rest of the month and the fixed costs.",
			sub_year: "Only what ZEPHYR measured or worked out: from {date}.",
			period: "Period of the bill",
			month: "Month",
			year: "Year",
			expected: "expected for {month}",
			expected_cap: "Expected for {month}",
			follows: "expectation follows after the first 3 days of the month",
			ask_fixed: "Fill in your fixed costs per month to see the expected bill (standing charge and grid operator minus the energy tax reduction; on your annual statement or in your contract).",
			to_tariffs: "To Settings → Tariffs",
			leg_sofar: "so far {v}",
			leg_rest: "rest of the month {v}",
			leg_fixed: "fixed costs {v}",
			sofar_rest: "Electricity this month so far {sofar} · rest of the month {rest}",
			without_battery: "Without battery",
			without_both: "without battery and solar",
			worth: "The battery is expected to save this month",
			worth_neg: "Without the battery this month would be expected to be cheaper, by",
			ask_advance: "Fill in your monthly advance payment to compare the bill with it.",
			advance_lower: "Advance {advance} per month → this month expected {diff} lower.",
			advance_higher: "Advance {advance} per month → this month expected {diff} higher.",
			advance_only: "Advance {advance} per month; the comparison follows with the expectation.",
			row_sofar: "Electricity so far",
			row_sofar_sub: "{from} – {to}, import − export, incl. VAT",
			row_sofar_today: "today, import − export, incl. VAT",
			row_rest: "Rest of the month",
			row_rest_sub: "{n} more days × avg {mean} per day (last {days} days)",
			row_rest_none: "no full day yet to estimate from",
			row_fixed: "Fixed costs",
			row_fixed_sub: "standing charge and grid operator − energy tax reduction",
			row_capacity: "Capacity tariff",
			row_capacity_sub: "average monthly peak {kw} kW, incl. VAT",
			row_fixed_year: "from the log, per day",
			not_filled: "not filled in",
			row_kwh: "Imported / exported so far",
			row_kwh_sub: "from the grid",
			year_incl: "so far, incl. fixed costs",
			no_year_expect: "No expectation for the year: use differs too much per season to estimate a year from a few months. Net metering is already in the quarter prices.",
			row_energy: "Electricity",
			total: "Total"
		},
		sp: {
			title: "Small power",
			intro: "In about 10 minutes ZEPHYR tests whether your set reaches small powers (150 W down to 30 W delivering, 100 and 50 W charging). Turn off your other controller first. Some power goes out of and into the battery; the cost is negligible.",
			start: "Start measurement",
			again: "Measure again",
			cost: "± 10 min · 1 flash write",
			stop: "Stop",
			step: "Step {n} of {of}",
			live: "Asked {asked}, reached {got}",
			pause: "Briefly at 0 W between two steps…",
			deliver_w: "{w} W delivering",
			charge_w: "{w} W charging",
			refused: "The measurement cannot start now:",
			why: {
				live: "Measuring works only in shadow mode. Set ZEPHYR to Shadow, start the measurement (± 10 min), then set it back to Active.",
				set_error: "The set reports an error.",
				soc: "The battery must be between 30 and 80 % (now {v} %).",
				solar: "Solar is coming in on the set; measure after sunset.",
				low_use: "Use is too low ({v} W); power would be exported. Try when more is on.",
				p1: "The P1 meter does not report.",
				foreign: "Something else still controls the set. Turn that off first (Zendure app/HEMS or an automation).",
				busy: "A test is already running.",
				flash: "Too many flash writes in the last hour; try later.",
				no_sets: "No set is online.",
				offline: "A set is offline.",
				fault: "The set reports an error."
			},
			last: "Last measurement · {when}",
			done: "done",
			aborted: {
				foreign: "aborted: other controller",
				p1: "aborted: P1 did not report",
				jump: "aborted: use jumped",
				soc: "aborted: battery too full or too empty",
				set_error: "aborted: set error",
				restart: "aborted: restart",
				stop: "stopped",
				offline: "aborted: set offline",
				error: "aborted: error"
			},
			col_asked: "Asked",
			col_got: "Reached",
			col_ok: "Steady",
			col_eff: "Efficiency",
			yes: "yes",
			no: "no",
			proposal: "Proposal:",
			prop_deliver: "deliver from {w} W",
			prop_deliver_none: "deliver: no low step reached",
			prop_charge: "charge from {w} W",
			prop_charge_none: "charge: no low step reached",
			no_proposal: "No proposal: no low step was steady enough.",
			passive: "During normal use",
			passive_intro: "Whenever a small limit is set (also by another controller), ZEPHYR counts whether the set reaches it. Last 30 days.",
			dir: {
				deliver: "Delivering",
				charge: "Charging"
			},
			band_cell: "{n}× · {pct} % reached",
			col_band: "Band",
			left_step: "{t} left",
			left_total: "{t} left in total",
			pause_short: "pause at 0 W"
		},
		card: {
			now: "Now",
			tomorrow_at: "after 13:00",
			not_loaded: "ZEPHYR is not loaded.",
			sets_title: "Battery",
			sets_sub: "{sets} sets · {packs} batteries · {kwh} kWh",
			delivering: "delivering",
			charging: "charging",
			idle: "idle",
			cycles: "Cycles",
			cycles_n: "{n} cycles",
			offline: "Offline",
			pack: "Battery {n}",
			name_prices: "ZEPHYR prices and plan",
			desc_prices: "Prices, plan and battery charge, as in the ZEPHYR panel.",
			name_sets: "ZEPHYR sets",
			desc_sets: "Power, charge per battery and cycles per set.",
			opt: {
				title: "Title (empty = default)",
				period: "Period",
				lane: "Lane with actions",
				height: "Chart height",
				packs: "Batteries per set",
				buttons: "Buttons today/tomorrow/48 h"
			},
			prices_short: "Prices",
			now_short: "now",
			today_short: "today",
			tomorrow_short: "tomorrow",
			sets_sub_1: "1 set · {packs} batteries · {kwh} kWh",
			state_del: "Delivering",
			state_chg: "Charging",
			state_idle: "Idle"
		},
		fq: {
			title: "Price forecast",
			ahead: "Days ahead",
			day: "Day {n}",
			sub: "Per source, day {n} ahead, over the last 14 days. Green = better.",
			rank_corr: "Order (rank correlation)",
			cheap_hit: "8 cheapest quarters hit",
			dear_hit: "8 dearest quarters hit",
			level_bias: "Level (mean offset)",
			mean_error: "Mean error",
			mean_error_anchored: "Error after adjusting",
			band: "Inside the band (raw → calibrated)",
			choice: "Choice:",
			advice: "{name} is better ({why}). ZEPHYR does not switch by itself.",
			no_advice: "no advice yet, {n} of the {of} days with both sources.",
			anchor_hint: "If the error after adjusting is lower for day 1 and 2, turn on adjusting in Settings → Sources.",
			offset: "{name} is ± {amount} {dir} in every quarter: looks like {part}. There is a repair message in Home Assistant.",
			too_high: "too high",
			too_low: "too low",
			part: {
				energy_tax_incl_vat: "the energy tax incl. VAT",
				energy_tax: "the energy tax",
				vat_on_market: "VAT on the market price"
			},
			why: {
				suspect_offset: "the other has a fixed offset",
				rank_corr: "better order",
				level_bias: "better level",
				mean_error: "smaller error"
			}
		}
	}
};
function Ve(e) {
	return e?.toLowerCase().startsWith("nl") ? "nl" : "en";
}
function N(e, t, n = {}) {
	let r = (e) => {
		let n = e;
		for (let e of t.split(".")) {
			if (typeof n != "object" || !n) return;
			n = n[e];
		}
		return typeof n == "string" ? n : void 0;
	};
	return (r(Be[e]) ?? r(Be.en) ?? t).replace(/\{(\w+)\}/g, (e, t) => t in n ? String(n[t]) : e);
}
// src/format.ts
var He = "−", Ue = /* @__PURE__ */ new Map(), We = /* @__PURE__ */ new Map();
function P(e, t) {
	let n = `${e}|${JSON.stringify(t)}`, r = Ue.get(n);
	return r || (r = new Intl.DateTimeFormat(e, t), Ue.set(n, r)), r;
}
function Ge(e, t) {
	let n = `${e}|${JSON.stringify(t)}`, r = We.get(n);
	return r || (r = new Intl.NumberFormat(e, t), We.set(n, r)), r;
}
function Ke(e, t, n) {
	return Ge(t, {
		minimumFractionDigits: n,
		maximumFractionDigits: n
	}).format(e);
}
function F(e, t) {
	let n = Ge(t, {
		style: "currency",
		currency: "EUR",
		minimumFractionDigits: 2,
		maximumFractionDigits: 2
	}).format(Math.abs(e));
	return e < 0 ? He + n : n;
}
function I(e, t) {
	return `${Ke(Math.round(Math.abs(e)), t, 0)} W`;
}
function L(e, t) {
	return (e > 0 ? "+" : e < 0 ? He : "") + I(e, t);
}
function R(e, t, n = 1) {
	return `${Ke(e, t, n)} kWh`;
}
function z(e, t) {
	return `${Ke(Math.round(e), t, 0)} %`;
}
function B(e, t, n) {
	return P(t, {
		hour: "2-digit",
		minute: "2-digit",
		hour12: !1,
		timeZone: n
	}).format(new Date(e));
}
function V(e, t, n) {
	return P(t, {
		weekday: "short",
		day: "numeric",
		month: "short",
		timeZone: n
	}).format(new Date(e));
}
function qe(e, t, n) {
	let r = P("en-CA", {
		year: "numeric",
		month: "2-digit",
		day: "2-digit",
		timeZone: n
	});
	return r.format(new Date(e)) === r.format(new Date(t));
}
// src/plan.ts
function Je(e, t) {
	return Math.max(0, Math.min(100, (e - t.lo) / (t.hi - t.lo) * 100));
}
function Ye(e, t, n) {
	if (!t?.length) return [];
	let r = new Map(t.map((e) => [new Date(e.start).getTime(), e])), i = [], a = [], o = () => {
		if (a.length) {
			let e = (e) => (100 - Je(e, n)).toFixed(2), t = a.map(({ i: t, f: n }) => `${t + .5},${e(n.buy)}`).join(" "), r = a.map(({ i: t, f: n }) => `${t + .5},${e(n.buy_high)}`), o = a.map(({ i: t, f: n }) => `${t + .5},${e(n.buy_low)}`).reverse();
			i.push({
				line: t,
				band: [...r, ...o].join(" ")
			});
		}
		a = [];
	};
	return e.forEach((e, t) => {
		let n = r.get(new Date(e.start).getTime());
		n ? a.push({
			i: t,
			f: n
		}) : o();
	}), o(), i;
}
function Xe(e) {
	return e.mode === "use" ? "fc_used" : e.compare?.first_action_differs ? "fc_would" : "fc_info";
}
function Ze(e, t, n) {
	if (!e?.length) return [];
	let r = new Set(t.map((e) => H(e.start, n))), i = /* @__PURE__ */ new Map();
	for (let t of e) {
		let e = H(t.start, n);
		r.has(e) || i.set(e, [...i.get(e) ?? [], t]);
	}
	return [...i.entries()].map(([e, t]) => ({
		day: e,
		avg: t.reduce((e, t) => e + t.buy, 0) / t.length,
		max: t.reduce((e, t) => t.buy > e.buy ? t : e),
		min: t.reduce((e, t) => t.buy < e.buy ? t : e)
	}));
}
var H = (e, t) => P("en-CA", {
	year: "numeric",
	month: "2-digit",
	day: "2-digit",
	timeZone: t
}).format(new Date(e));
function Qe(e, t) {
	let n = [];
	for (let r of e) {
		let e = H(r.start, t);
		n[n.length - 1] !== e && n.push(e);
	}
	return n;
}
function $e(e, t, n) {
	if (t === "both") return e;
	let r = Qe(e, n)[t === "today" ? 0 : 1];
	return r ? e.filter((e) => H(e.start, n) === r) : [];
}
function U(e, t, n) {
	let r = Qe(e, n)[t];
	return r ? e.filter((e) => H(e.start, n) === r) : [];
}
function W(e) {
	let t = e.filter((e) => e.buy !== null && !e.indicative);
	if (!t.length) return null;
	let n = t[0], r = t[0], i = 0;
	for (let e of t) {
		let t = e.buy;
		t < n.buy && (n = e), t > r.buy && (r = e), i += t;
	}
	return {
		min: n,
		max: r,
		avg: i / t.length
	};
}
function G(e, t = Date.now()) {
	let n = e.findIndex((e) => !e.past);
	if (n !== 0) return n;
	let r = new Date(e[0].start).getTime();
	return t >= r && t < r + 9e5 ? 0 : -1;
}
function et(e) {
	let t = [];
	return e.forEach((e, n) => {
		let r = t[t.length - 1], i = e.empty && !e.past ? "empty" : e.action;
		r && r.action === i && r.past === e.past ? r.count += 1 : t.push({
			action: i,
			past: e.past,
			from: n,
			count: 1
		});
	}), t;
}
function tt(e) {
	let t = e.flatMap((e) => [e.buy, e.sell !== null && e.sell < 0 ? e.sell : null]).filter((e) => e !== null);
	if (!t.length) return {
		lo: 0,
		hi: .4
	};
	let n = Math.min(0, Math.floor(Math.min(...t) * 20) / 20);
	return {
		lo: n,
		hi: Math.max(n + .05, Math.ceil(Math.max(...t) * 20) / 20)
	};
}
function nt(e, t) {
	let n = t.hi - t.lo, r = Math.min(e, 0), i = Math.max(e, 0);
	return {
		bottom: (r - t.lo) / n * 100,
		height: Math.max((i - r) / n * 100, .8)
	};
}
function rt(e, t, n) {
	let r = P("en-GB", {
		hour: "2-digit",
		minute: "2-digit",
		hour12: !1,
		timeZone: n
	}), i = [];
	return e.forEach((e, n) => {
		let [a, o] = r.format(new Date(e.start)).split(":").map(Number);
		o === 0 && a % t === 0 && i.push(n);
	}), i;
}
function it(e, t) {
	let n = G(e), r = [];
	if (n >= 0 && t !== null) r.push(`${n},${(100 - t).toFixed(1)}`);
	else if (n < 0) {
		let t = e.find((e) => !e.past && e.soc !== null);
		t && t.soc !== null && r.push(`0,${(100 - t.soc).toFixed(1)}`);
	}
	return e.forEach((e, t) => {
		!e.past && e.soc !== null && r.push(`${t + 1},${(100 - e.soc).toFixed(1)}`);
	}), r.join(" ");
}
function at(e, t) {
	let n = G(e), r = [], i = [];
	return e.forEach((e, t) => {
		e.past && (e.soc === null ? (i.length && r.push(i), i = []) : i.push(`${t + 1},${(100 - e.soc).toFixed(1)}`));
	}), i.length && (n >= 0 && t !== null && i[i.length - 1].startsWith(`${n},`) && i.push(`${n},${(100 - t).toFixed(1)}`), r.push(i)), r.filter((e) => e.length > 1).map((e) => e.join(" "));
}
function ot(e) {
	if (!e.some((e) => e.solar !== null)) return null;
	let t = Math.max(.05, ...e.map((e) => e.solar ?? 0));
	return e.map((e) => {
		let n = e.solar ?? 0, r = (e.load ?? 0) + (e.excluded ?? 0) + (e.appliances ?? 0);
		return {
			height: n > 0 ? Math.round(n / t * 1e3) / 10 : 0,
			past: e.past,
			over: n > 0 && e.load !== null && n > r
		};
	});
}
function st(e, t) {
	return e <= .005 ? null : Math.round((t - e) / e * 100);
}
function ct(e, t) {
	if (!e.length) return [];
	let n = new Date(e[0].start).getTime(), r = e.length, i = [], a = [];
	for (let e of [...t].sort((e, t) => e.start.localeCompare(t.start))) {
		let t = (new Date(e.start).getTime() - n) / 9e5, o = Math.max(.5, e.minutes / 15);
		if (t + o <= 0 || t >= r) continue;
		let s = Math.max(0, t), c = Math.min(r, t + o), l = a.findIndex((e) => e <= s);
		l < 0 && (l = a.length), a[l] = c, i.push({
			name: e.name,
			fixed: e.fixed,
			left: s,
			width: c - s,
			row: l
		});
	}
	return i;
}
function lt(e, t) {
	let n = e.filter((e) => !e.past && e.sell !== null && e.sell < 0);
	if (!n.length) return null;
	let r = Qe(e, t)[0], i = n.some((e) => H(e.start, t) === r), a = n.some((e) => H(e.start, t) !== r);
	return {
		hours: n.length / 4,
		cost: n.reduce((e, t) => e + (t.export_cost ?? 0), 0),
		when: i && a ? "both" : i ? "today" : "tomorrow"
	};
}
var ut = .1;
function dt(e, t, n = ut) {
	let r = /* @__PURE__ */ new Map();
	for (let n of e) {
		if (n.buy === null) continue;
		let e = H(n.start, t), i = r.get(e);
		i ? i.push(n.buy) : r.set(e, [n.buy]);
	}
	let i = new Map([...r].map(([e, t]) => [e, {
		mean: t.reduce((e, t) => e + t, 0) / t.length,
		lo: Math.min(...t),
		hi: Math.max(...t)
	}])), a = /* @__PURE__ */ new Map();
	for (let r of e) {
		if (r.buy === null) continue;
		let e = i.get(H(r.start, t));
		if (!e) continue;
		let o = Math.abs(e.mean) * n, s = e.mean - o, c = e.mean + o;
		e.mean > 0 && r.buy <= s ? a.set(r.start, {
			band: "cheap",
			k: e.lo < s ? (s - r.buy) / (s - e.lo) : 1
		}) : e.mean > 0 && r.buy >= c ? a.set(r.start, {
			band: "dear",
			k: e.hi > c ? (r.buy - c) / (e.hi - c) : 1
		}) : a.set(r.start, {
			band: "mid",
			k: 0
		});
	}
	return a;
}
var ft = ["#65A982", "#238B57"], pt = ["#D77979", "#C74747"];
function mt(e) {
	if (!e || e.band === "mid") return null;
	let t = e.k < .5 ? 0 : 1;
	return (e.band === "cheap" ? ft : pt)[t];
}
function ht(e) {
	if (!e.some((e) => e.solar !== null)) return null;
	let t = 0, n = 0;
	for (let r of e) t += r.solar ?? 0, r.past || (n += r.solar ?? 0);
	return {
		total: t,
		rest: n
	};
}
// src/theme.ts
var gt = o`
  :host {
    --z-bg: #f4f5f2;
    --z-card: #ffffff;
    --z-border: #e1e4de;
    --z-text: #1a1e1c;
    --z-muted: #565d59;
    --z-track: #e8ebe6;
    --z-on-text: #ffffff;
    --z-charge: #1f5fc4;
    --z-deliver: #f0a04b;
    --z-hold-a: #aeb8c8;
    --z-hold-b: #eef1f6;
    --z-hold: #a7b0b8;
    --z-empty: #c9ced2;
    --z-solar-over: #b5ac5a;
    --z-export: #16917a;
    --z-import: #c62828;
    --z-solar: #f2c230;
    --z-warn-bg: #fdebd5;
    --z-warn-text: #5c3300;
    --z-info-bg: #eef3fb;
    --z-bar: #8c9792;
    --z-good-bg: #ddf2ec;
    --z-good-text: #0b5a4b;
    --z-bad-bg: #fbdcdc;
    --z-bad-text: #7a1414;
    /* House picture on Stroom: flow lines, boxes and labels (light: the ontwerpchat mock). */
    --h-sun: #f2a900;
    --h-batt: #1fb866;
    --h-grid: #e5484d;
    --h-house: #2f8cff;
    --h-ev: #8b5cf6;
    --h-exp: #e5484d;
    --h-box: #ffffff;
    --h-pill: #ffffff;
    --z-font: Inter, system-ui, -apple-system, "Segoe UI", sans-serif;
    --z-font-head: "Space Grotesk", Inter, system-ui, sans-serif;
  }
  :host([dark]) {
    --z-bg: #0f1211;
    --z-card: #191d1b;
    --z-border: #2b312e;
    --z-text: #ecefec;
    --z-muted: #a4aca7;
    --z-track: #2b312e;
    --z-on-text: #0f1211;
    /* Plan colours (kleurstijl, 02-12): muted, solid; the prices stay dominant. */
    --z-charge: #668eb8;
    --z-deliver: #c18d60;
    --z-hold-a: #56607a;
    --z-hold-b: #232833;
    --z-hold: #78838c;
    --z-empty: #41494f;
    --z-export: #65a69a;
    --z-import: #ff7a7a;
    --z-solar: #c5ab59;
    --z-solar-over: #a9a16b;
    --z-warn-bg: #3a2a14;
    --z-warn-text: #f7d4a8;
    --z-info-bg: #1b2433;
    --z-bar: #858b89;
    --z-good-bg: #163b33;
    --z-good-text: #9fe3cf;
    --z-bad-bg: #3d1a1a;
    --z-bad-text: #f5b4b4;
    --h-sun: #ffcf1f;
    --h-batt: #22d3b5;
    --h-grid: #ff4d4d;
    --h-house: #2f8cff;
    --h-ev: #a86bff;
    --h-exp: #ff3b3b;
    --h-box: #202523;
    --h-pill: #191d1b;
  }
`;
function K(e) {
	switch (e) {
		case "charge": return "var(--z-charge)";
		case "deliver": return "var(--z-deliver)";
		case "export": return "var(--z-export)";
		case "hold": return "var(--z-hold)";
		case "hold_export": return "linear-gradient(var(--z-export) 0 30%, var(--z-hold) 30% 100%)";
		case "empty": return "var(--z-empty)";
		default: return "var(--z-muted)";
	}
}
// \0@oxc-project+runtime@0.156.0/helpers/esm/decorate.js
function q(e, t, n, r) {
	var i = arguments.length, a = i < 3 ? t : r === null ? r = Object.getOwnPropertyDescriptor(t, n) : r, o;
	if (typeof Reflect == "object" && typeof Reflect.decorate == "function") a = Reflect.decorate(e, t, n, r);
	else for (var s = e.length - 1; s >= 0; s--) (o = e[s]) && (a = (i < 3 ? o(a) : i > 3 ? o(t, n, a) : o(t, n)) || a);
	return i > 3 && a && Object.defineProperty(t, n, a), a;
}
// src/prices-plan.ts
var _t = "zephyr.period", vt = (e, t) => Ge(t, { maximumFractionDigits: 2 }).format(e), yt = [
	["today", "plan.today"],
	["tomorrow", "plan.tomorrow"],
	["both", "plan.both"]
];
function bt() {
	try {
		let e = window.localStorage.getItem(_t);
		return e === "tomorrow" || e === "both" ? e : "today";
	} catch {
		return "today";
	}
}
var J = class extends k {
	constructor(...e) {
		super(...e), this.uiLang = "en", this.locale = "en", this.timeZone = "UTC", this.narrow = !1, this.runs = [], this.embedded = !1, this.opts = {}, this.period = bt(), this.sel = null, this.fcInfo = !1, this.scrolledFor = "";
	}
	tr(e, t = {}) {
		return N(this.uiLang, e, t);
	}
	pick(e) {
		this.period = e, this.dispatchEvent(new CustomEvent("zephyr-period", {
			detail: e,
			bubbles: !0,
			composed: !0
		})), this.sel = null, this.scrolledFor = "";
		try {
			window.localStorage.setItem(_t, e);
		} catch {}
	}
	updated(e) {
		let t = this.renderRoot.querySelector(".scroll"), n = this.visible(), r = `${this.period}|${this.view?.now ?? ""}`;
		if (!t || t.scrollWidth <= t.clientWidth || this.scrolledFor === r) return;
		this.scrolledFor = r;
		let i = G(n);
		i > 0 && (t.scrollLeft = Math.max(0, i - 8) / n.length * t.scrollWidth);
	}
	visible() {
		return this.view ? $e(this.view.quarters, this.period, this.timeZone) : [];
	}
	render() {
		let e = this.view;
		if (!e) return C`<section class="card">
        <div class="skeleton" aria-hidden="true"></div>
      </section>`;
		let t = this.visible(), n = U(e.quarters, 0, this.timeZone), r = U(e.quarters, 1, this.timeZone), i = W(n), a = W(r), o = G(e.quarters), s = o >= 0 ? e.quarters[o] : void 0, c = this.period === "today" ? "plan.title_today" : this.period === "tomorrow" ? "plan.title_tomorrow" : "plan.title_both";
		return this.embedded ? this.renderEmbedded(e, t) : C`<section class="card" aria-label=${this.tr("plan.title")}>
      <div class="head">
        <h2>
          ${this.tr("plan.title")} · ${this.tr(c)}
          ${e.price_forecast?.slots.length ? C`<button
                  type="button"
                  class=${this.fcInfo ? "info on" : "info"}
                  aria-expanded=${this.fcInfo ? "true" : "false"}
                  aria-label=${this.tr("plan.fc_info_label")}
                  @click=${() => this.fcInfo = !this.fcInfo}
                >
                  i
                </button>` : T}
        </h2>
        <div class="tabs" role="group" aria-label=${this.tr("plan.period")}>
          ${yt.map(([e, t]) => C`<button
                type="button"
                class=${this.period === e ? "on" : ""}
                aria-pressed=${this.period === e ? "true" : "false"}
                @click=${() => this.pick(e)}
              >
                ${this.tr(t)}
              </button>`)}
        </div>
      </div>
      ${this.fcInfo ? this.forecastInfo(e) : T}
      <div class="prices">
        <div class="cell now">
          <span class="cap"
            >${this.tr("plan.now", { time: s ? B(s.start, this.locale, this.timeZone) : "–" })}</span
          >
          <span class="value"
            >${s?.buy == null ? "–" : F(s.buy, this.locale)}</span
          >
          <span class="sub">${this.tr("plan.per_kwh")}</span>
        </div>
        ${this.statCell(n, i, "plan.today")}
        ${this.statCell(r, a, "plan.tomorrow", !0)}
      </div>
      ${this.notes(e, a)}${this.forecastNotes(e, t)}
      ${t.length ? this.chart(t) : C`<p class="empty">${this.tr("plan.no_quarters")}</p>`}
      ${this.legend(t)}
      <slot></slot>
    </section>`;
	}
	renderEmbedded(e, t) {
		let n = G(e.quarters), r = n >= 0 ? e.quarters[n] : void 0, i = W(U(e.quarters, 0, this.timeZone)), a = W(U(e.quarters, 1, this.timeZone)), o = (e) => e ? `${F(e.min.buy, this.locale)} – ${F(e.max.buy, this.locale)}` : null, s = this.opts.title ?? this.tr("card.prices_short"), c = this.opts.buttons ? C`<div
          class="cbuttons"
          role="group"
          aria-label=${this.tr("plan.period")}
        >
          ${yt.map(([e, t]) => C`<button
                type="button"
                class=${this.period === e ? "on" : ""}
                aria-pressed=${this.period === e ? "true" : "false"}
                @click=${() => this.pick(e)}
              >
                ${this.tr(t)}
              </button>`)}
        </div>` : T;
		return C`<section
      class="card embedded compact"
      aria-label=${s || this.tr("card.prices_short")}
    >
      <div class="chead">
        <div class="ctop">
          <span
            >${s ? C`<b class="ctitle">${s}</b>` : T}
            <span class="cmuted">${this.tr("card.now_short")}</span>
            <b class="cnow"
              >${r?.buy == null ? "–" : F(r.buy, this.locale)}</b
            ></span
          >
          ${c}
        </div>
        <span class="cmuted cranges"
          >${i ? C`${this.tr("card.today_short")} <b>${o(i)}</b>` : T}
          ${i ? " · " : ""}${this.tr("card.tomorrow_short")}
          <b>${o(a) ?? this.tr("card.tomorrow_at")}</b></span
        >
      </div>
      ${t.length ? this.chart(t) : C`<p class="empty">${this.tr("plan.no_quarters")}</p>`}
    </section>`;
	}
	spreadText(e) {
		let t = e.max.buy, n = st(e.avg, t);
		return n === null ? this.tr("plan.spread", { value: F(t - e.avg, this.locale) }) : this.tr("plan.spread", { value: `${n} %` });
	}
	statCell(e, t, n, r = !1) {
		let i = e.length ? V(e[0].start, this.locale, this.timeZone) : "";
		if (!t) return C`<div class="cell">
        <span class="cap">${this.tr(n)} · ${i}</span>
        <span class="value small">${this.tr("plan.unknown")}</span>
        <span class="sub">${r ? this.tr("plan.expected_at") : ""}</span>
      </div>`;
		let a = r && this.view?.tomorrow_known_at ? ` · ${this.tr("plan.known_at", { time: B(this.view.tomorrow_known_at, this.locale, this.timeZone) })}` : "";
		return C`<div class="cell">
      <span class="cap">${this.tr(n)} · ${i}</span>
      <span class="value"
        >${F(t.min.buy, this.locale)} –
        ${F(t.max.buy, this.locale)}<span
          class="spread"
          title=${this.tr("plan.spread_title")}
          >${this.spreadText(t)}</span
        ></span
      >
      <span class="sub"
        >${this.tr("plan.stats", {
			avg: F(t.avg, this.locale),
			low: B(t.min.start, this.locale, this.timeZone),
			high: B(t.max.start, this.locale, this.timeZone)
		})}${a}</span
      >
      ${this.sunLine(e, r)}
    </div>`;
	}
	sunLine(e, t) {
		let n = ht(e);
		return n ? C`<span class="sub sun"
      ><span class="dot"></span>${this.tr(t ? "plan.sun_day" : "plan.sun_today", { kwh: R(n.total, this.locale) })}${!t && n.rest > .05 && n.rest < n.total - .05 ? ` · ${this.tr("plan.sun_rest", { kwh: R(n.rest, this.locale) })}` : ""}</span
    >` : T;
	}
	notes(e, t) {
		let n = [];
		if (e.state === "no_prices" && n.push(C`<p class="note warn">${this.tr("plan.no_prices")}</p>`), e.state === "price_reserve" && n.push(C`<p class="note">${this.tr("plan.reserve")}</p>`), !t && this.period !== "today") {
			let t = e.price_forecast, r = t?.mode === "use" && t.slots.length ? "plan.indicative_forecast" : "plan.indicative";
			n.push(C`<p class="note">
          ${this.tr(r, { name: t?.source?.name ?? "jeroen.nl" })}
        </p>`);
		}
		let r = e.curtail_mode === "curtail_off" ? lt(e.quarters, this.timeZone) : null;
		return r && r.cost >= .01 && n.push(C`<p class="note warn negnote">
          ${this.tr(`plan.neg_${r.when}`, {
			hours: vt(r.hours, this.locale),
			euro: F(r.cost, this.locale)
		})}
          <button
            type="button"
            class="link"
            @click=${() => this.dispatchEvent(new CustomEvent("zephyr-open-settings", {
			detail: "planner:curtail",
			bubbles: !0,
			composed: !0
		}))}
          >
            ${this.tr("plan.neg_link")}
          </button>
        </p>`), n.length ? C`${n}` : T;
	}
	forecastInfo(e) {
		let t = e.price_forecast?.value !== "mid";
		return C`<div class="fcinfo" role="note">
      <p>
        <span class="fsw fbar"></span
        >${this.tr(t ? "plan.fc_info_bar_low" : "plan.fc_info_bar_mid")}
      </p>
      <p><span class="fsw fdash"></span>${this.tr("plan.fc_info_line")}</p>
      <p><span class="fsw fband2"></span>${this.tr("plan.fc_info_band")}</p>
      ${t ? C`<p class="muted">${this.tr("plan.fc_info_careful")}</p>` : T}
    </div>`;
	}
	forecastNotes(e, t) {
		let n = e.price_forecast;
		if (!n || !n.slots.length) return T;
		let r = Xe(n), i = C` · ${this.tr(`plan.${r}`, { action: this.tr(`plan.fc_action_${n.compare?.action_with ?? "H"}`) })} ·
      <span class="src"
        >${this.tr("plan.fc_source", { name: n.source.name })}</span
      >`, a = Ze(n.slots, t, this.timeZone);
		return a.length ? C`${a.map((e, t) => C`<p class="fcline">
          <b
            >${this.tr("plan.fc_label")}
            ${V(e.max.start, this.locale, this.timeZone)}</b
          >
          · ${F(e.min.buy, this.locale)} – ${F(e.max.buy, this.locale)} ·
          ${this.tr("plan.fc_stats", {
			avg: F(e.avg, this.locale),
			lowat: B(e.min.start, this.locale, this.timeZone),
			at: B(e.max.start, this.locale, this.timeZone)
		})}${t === a.length - 1 ? i : T}
        </p>`)}` : C`<p class="fcline">
        <b>${this.tr("plan.fc_label")}</b>${i}
      </p>`;
	}
	chart(e) {
		let t = e.length, n = dt(this.view?.quarters ?? e, this.timeZone), r = tt(e), i = e.length ? new Date(e[0].start).getTime() : 0, a = e.length ? new Date(e[t - 1].start).getTime() : 0;
		for (let e of this.view?.price_forecast?.slots ?? []) {
			let t = new Date(e.start).getTime();
			t >= i && t <= a && (r.hi = Math.max(r.hi, Math.ceil(e.buy_high * 20) / 20));
		}
		let o = G(e), s = (e) => `${(e / t * 100).toFixed(3)}%`, c = Qe(e, this.timeZone), l = c.length > 1 ? new Date(U(e, 1, this.timeZone)[0].start).getTime() : null, u = l === null ? -1 : e.findIndex((e) => new Date(e.start).getTime() >= l), d = [];
		for (let t = 0; t < c.length; t++) {
			let n = W(U(e, t, this.timeZone));
			n && (d.push({
				q: n.min,
				i: e.indexOf(n.min),
				kind: "plan.lowest"
			}), d.push({
				q: n.max,
				i: e.indexOf(n.max),
				kind: "plan.highest"
			}));
		}
		let f = this.embedded, ee = rt(e, f ? this.period === "both" ? 12 : 6 : this.period === "both" ? 6 : 3, this.timeZone), p = this.sel !== null && this.sel < t ? this.sel : null, m = it(e, this.view?.soc_now ?? null), te = at(e, this.view?.soc_now ?? null), ne = r.lo < 0 ? (0 - r.lo) / (r.hi - r.lo) * 100 : null;
		return C`<div class="scroll">
      <div class="chart ${t > 100 ? "wide" : ""} ${f ? "compact" : ""}">
        <div class="axis left" aria-hidden="true">
          <span>${F(r.hi, this.locale)}</span
          ><span>${F((r.hi + r.lo) / 2, this.locale)}</span
          ><span>${F(r.lo, this.locale)}</span>
        </div>
        <div class="axis right" aria-hidden="true">
          <span>100 %</span><span>50 %</span><span>0 %</span>
        </div>
        <div
          class="plot"
          tabindex="0"
          role="img"
          aria-label=${this.summary(e)}
          @pointermove=${(e) => this.hover(e, t)}
          @pointerleave=${() => this.sel = null}
          @keydown=${(e) => this.key(e, t, o)}
          @blur=${() => this.sel = null}
        >
          <div class="grid" style="top:0"></div>
          <div class="grid" style="top:50%"></div>
          ${ne === null ? T : C`<div class="zero" style="bottom:${ne}%"></div>`}
          ${e.map((e, t) => {
			if (e.buy === null) return T;
			let i = nt(e.buy, r), a = `bar${e.past ? " past" : ""}${e.indicative ? " ind" : ""}${t === o ? " cur" : ""}${t === p ? " focus" : ""}`, c = t === o || t === p ? null : mt(n.get(e.start)), l = e.sell !== null && e.sell < 0 ? nt(e.sell, r) : null;
			return C`<div
                class=${a}
                style="left:${s(t)};width:${s(1)};bottom:${i.bottom}%;height:${i.height}%${c ? `;--bar:${c}` : ""}"
              ></div>
              ${l ? C`<div class=${`neg${e.past ? " past" : ""}`} style="left:${s(t)};width:${s(1)};bottom:${l.bottom}%;height:${l.height}%"></div>` : T}
              ${(e.curtail_kwh ?? 0) > 0 ? C`<span class="cut" style="left:${s(t + .5)}" title=${this.tr("plan.curtail_mark")}></span>` : T}`;
		})}
          <svg
            viewBox="0 0 ${t} 100"
            preserveAspectRatio="none"
            aria-hidden="true"
          >
            ${Ye(e, this.view?.price_forecast?.slots, r).map((e) => Ce`<polygon class="fband" points=${e.band}></polygon><polyline class="fline" points=${e.line}></polyline>`)}
            ${te.map((e) => Ce`<polyline class="halo" points=${e}></polyline><polyline class="soc measured" points=${e}></polyline>`)}
            ${m ? Ce`<polyline class="halo" points=${m}></polyline><polyline class="soc" points=${m}></polyline>` : T}
          </svg>
          ${u > 0 ? C`<div class="split" style="left:${s(u)}"></div>
                  <span class="dayname" style="left:calc(${s(u)} + 6px)"
                    >${V(e[u].start, this.locale, this.timeZone)}</span
                  >` : T}
          ${d.map(({ q: e, i: n }) => {
			let i = Math.min(94, Math.max(6, (n + .5) / t * 100)), a = nt(e.buy, r);
			return C`<span
              class="mark"
              style="left:${i}%;bottom:calc(${a.bottom + a.height}% + 6px)"
              >${F(e.buy, this.locale)} ·
              ${B(e.start, this.locale, this.timeZone)}</span
            >`;
		})}
          ${o >= 0 ? C`<div class="nowline" style="left:${s(o)}"></div>
                  <span class="nowpill" style="left:${s(o)}"
                    >${this.tr("plan.now_short")}</span
                  >` : T}
          ${p === null ? T : this.tooltip(e[p], p, t)}
        </div>
        <div
          class="band"
          aria-hidden="true"
          ?hidden=${this.embedded && this.opts.lane === !1}
        >
          ${et(e).map((e) => C`<div
                class=${e.past ? "seg past" : "seg"}
                style="flex:${e.count} 1 0;background:${e.action ? K(e.action) : "transparent"}"
              ></div>`)}
        </div>
        ${this.embedded ? T : C`${this.sun(e)} ${this.runLane(e)}`}
        <div class="ticks" aria-hidden="true">
          ${ee.map((t) => C`<span style="left:${s(t)}">${B(e[t].start, this.locale, this.timeZone)}</span>`)}
        </div>
      </div>
    </div>`;
	}
	runLane(e) {
		let t = ct(e, this.runs);
		if (!t.length) return T;
		let n = e.length;
		return C`<div
      class="runlane"
      style="height:${(Math.max(...t.map((e) => e.row)) + 1) * 20}px"
      aria-label=${this.tr("plan.runs_label")}
    >
      ${t.map((e) => C`<div
            class="run"
            style="left:${(e.left / n * 100).toFixed(3)}%;width:${(e.width / n * 100).toFixed(3)}%;top:${e.row * 20}px"
            title=${e.name}
          >
            ${e.fixed ? "🔒 " : ""}${e.name}
          </div>`)}
    </div>`;
	}
	sun(e) {
		let t = ot(e);
		return t ? C`<div class="sunlane" aria-hidden="true">
      ${t.map((e) => C`<div class="sq">
            ${e.height > 0 ? C`<i class=${`${e.past ? "" : "fut"}${e.over ? " over" : ""}`} style="height:${e.height}%"></i>` : T}
          </div>`)}
    </div>` : T;
	}
	hover(e, t) {
		let n = e.currentTarget.getBoundingClientRect(), r = Math.floor((e.clientX - n.left) / n.width * t);
		this.sel = Math.max(0, Math.min(t - 1, r));
	}
	key(e, t, n) {
		let r = e.shiftKey ? 4 : 1;
		if (e.key === "ArrowRight") this.sel = Math.min(t - 1, (this.sel ?? Math.max(n, 0)) + r);
		else if (e.key === "ArrowLeft") this.sel = Math.max(0, (this.sel ?? Math.max(n, 0)) - r);
		else if (e.key === "Escape") this.sel = null;
		else return;
		e.preventDefault();
	}
	tooltip(e, t, n) {
		let r = (t + .5) / n * 100, i = (r > 60 ? "right" : "left") == "left" ? `left:calc(${r}% + 10px)` : `right:calc(${100 - r}% + 10px)`, a = e.action ? (e.empty && !e.past ? this.tr("plan.tip_empty") : this.tr(`action.${e.action}`)) + (e.past ? ` (${this.tr("plan.actual")})` : e.indicative ? ` (${this.tr("plan.indicative_short")})` : "") : e.past ? this.tr("plan.no_record") : null;
		return C`<div class="tip" role="status" style=${i}>
      <strong
        >${V(e.start, this.locale, this.timeZone)}
        ${B(e.start, this.locale, this.timeZone)}</strong
      >
      ${e.buy === null ? C`<span>${this.tr("plan.unknown")}</span>` : C`<span
                >${this.tr("plan.tip_buy", { price: F(e.buy, this.locale) })}</span
              >
              <span class=${e.sell !== null && e.sell < 0 ? "negtext" : ""}
                >${this.tr("plan.tip_sell", { price: F(e.sell, this.locale) })}</span
              >
              ${(e.curtail_kwh ?? 0) > 0 ? C`<span
                      >${this.tr("plan.tip_curtail", {
			price: F(e.sell, this.locale),
			kwh: R(e.curtail_kwh ?? 0, this.locale, 1)
		})}</span
                    >` : (e.export_cost ?? 0) > 0 ? C`<span
                        >${this.tr("plan.tip_export_cost", { euro: F(e.export_cost ?? 0, this.locale) })}</span
                      >` : T}`}
      ${a ? C`<span>${a}</span>` : T}
      ${e.soc === null ? T : C`<span>${this.tr(e.past ? "plan.tip_soc_past" : "plan.tip_soc", { soc: z(e.soc, this.locale) })}</span>`}
      ${e.solar !== null && e.load !== null ? C`<span
              >${this.tr(e.past ? "plan.tip_energy_past" : "plan.tip_energy", {
			solar: R(e.solar, this.locale, 2),
			load: R(e.load, this.locale, 2)
		})}</span
            >` : T}
      ${e.excluded ? C`<span>${this.tr("plan.tip_airco", { kwh: R(e.excluded, this.locale, 2) })}</span>` : T}
      ${e.appliances ? C`<span>${this.tr("plan.tip_appliances", { kwh: R(e.appliances, this.locale, 2) })}</span>` : T}
    </div>`;
	}
	summary(e) {
		let t = W(e);
		return t ? this.tr("plan.aria", {
			low: F(t.min.buy, this.locale),
			low_time: B(t.min.start, this.locale, this.timeZone),
			high: F(t.max.buy, this.locale),
			high_time: B(t.max.start, this.locale, this.timeZone)
		}) : this.tr("plan.title");
	}
	legend(e = []) {
		let t = e.some((e) => e.sell !== null && e.sell < 0), n = (e, t, n = "sw") => C`<span class="li"
        ><span class=${n} style="background:${e}"></span
        >${this.tr(t)}</span
      >`;
		return C`<div class="legend">
      <span class="li"
        ><span
          class="sw"
          style="background:${mt({
			band: "cheap",
			k: .6
		})}"
        ></span
        ><span class="sw" style="background:var(--z-bar)"></span
        ><span
          class="sw"
          style="background:${mt({
			band: "dear",
			k: .6
		})}"
        ></span
        >${this.tr("plan.legend_price_bands")}</span
      >
      ${n(K("charge"), "action.charge")}
      ${n(K("deliver"), "action.deliver")}
      ${n(K("hold"), "action.hold")}
      ${n(K("export"), "action.export")}
      ${e.some((e) => e.action === "hold_export") ? n(K("hold_export"), "action.hold_export") : T}
      ${e.some((e) => e.empty && !e.past) ? n(K("empty"), "plan.legend_empty") : T}
      ${n("var(--z-solar)", "plan.legend_solar")}
      ${n("var(--z-solar-over)", "plan.legend_solar_over")}
      ${t ? n("var(--z-red, #d64545)", "plan.legend_negative") : T}
      <span class="li"
        ><span class="line solid"></span
        >${this.tr("plan.legend_soc_past")}</span
      >
      <span class="li"
        ><span class="line"></span>${this.tr("plan.legend_soc")}</span
      >
      <span class="li">${this.tr("plan.legend_past")}</span>
    </div>`;
	}
	static {
		this.styles = [o`
      :host {
        display: block;
      }
      h2 .info {
        margin-left: 6px;
        width: 20px;
        height: 20px;
        border-radius: 50%;
        border: 1px solid var(--z-accent, #7fa7dc);
        background: transparent;
        color: var(--z-accent, #7fa7dc);
        font: italic 600 12px/1 serif;
        cursor: pointer;
        vertical-align: 2px;
      }
      h2 .info.on {
        background: var(--z-accent-soft, rgba(127, 167, 220, 0.2));
      }
      .fcinfo {
        background: var(--z-accent-soft, rgba(127, 167, 220, 0.12));
        border-radius: 8px;
        padding: 8px 12px;
        margin: 0 0 10px;
        font-size: 12.5px;
      }
      .fcinfo p {
        margin: 3px 0;
        display: flex;
        align-items: center;
        gap: 8px;
      }
      .fcinfo .muted {
        color: var(--z-muted);
      }
      .fcinfo .fsw {
        flex: none;
        width: 18px;
        height: 10px;
        border-radius: 2px;
      }
      .fcinfo .fsw.fbar {
        background: var(--z-bar);
        opacity: 0.55;
      }
      .fcinfo .fsw.fdash {
        height: 0;
        border-top: 2px dashed var(--z-text);
        border-radius: 0;
      }
      .fcinfo .fsw.fband2 {
        background: var(--z-accent, #7fa7dc);
        opacity: 0.3;
      }
      .card {
        background: var(--z-card);
        border: 1px solid var(--z-border);
        border-radius: 16px;
        padding: 20px 24px 18px;
        display: flex;
        flex-direction: column;
        gap: 16px;
        color: var(--z-text);
        font-family: var(--z-font);
      }
      .sun .dot {
        display: inline-block;
        width: 8px;
        height: 8px;
        border-radius: 2px;
        background: var(--z-sun, #f2c94c);
        margin-right: 6px;
        vertical-align: 0;
      }
      .spread {
        margin-left: 10px;
        padding: 2px 8px;
        border-radius: 999px;
        background: var(--z-info-bg);
        font-family: var(--z-font);
        font-size: 12px;
        font-weight: 600;
        vertical-align: middle;
        white-space: nowrap;
      }
      .chart.compact {
        padding: 20px 0 0 0;
      }
      .chart.compact .axis,
      .chart.compact .nowpill {
        display: none;
      }
      .chart.compact .band {
        height: 5px;
        margin-top: 4px;
      }
      .chart.compact .ticks span {
        font-size: 10px;
      }
      /* Period buttons in the header, right of the price now (mock A, 04-12). */
      .ctop {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 6px 8px;
        flex-wrap: wrap;
      }
      .cbuttons {
        display: inline-flex;
        padding: 2px;
        border-radius: 999px;
        background: var(--z-track);
      }
      .cbuttons button {
        min-height: 26px;
        padding: 0 10px;
        border: 0;
        border-radius: 999px;
        background: none;
        color: var(--z-muted);
        font: inherit;
        font-size: 12px;
        cursor: pointer;
      }
      .cbuttons button.on {
        background: var(--z-text);
        color: var(--z-on-text, #111);
        font-weight: 600;
      }
      .chead {
        display: flex;
        flex-direction: column;
        gap: 2px;
      }
      .ctitle {
        font-size: 14px;
        margin-right: 6px;
      }
      .cmuted {
        color: var(--z-muted);
        font-size: 12px;
      }
      .cmuted b {
        color: var(--z-text);
      }
      .cnow {
        font-family: var(--z-font-head);
        font-size: 20px;
        font-variant-numeric: tabular-nums;
      }
      .card.embedded {
        background: none;
        border: 0;
        border-radius: 0;
        padding: 0;
        gap: 10px;
      }
      .band[hidden] {
        display: none;
      }
      .skeleton {
        height: 320px;
        border-radius: 12px;
        background: var(--z-track);
      }
      .head {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
      }
      h2 {
        margin: 0;
        font-family: var(--z-font-head);
        font-size: 20px;
      }
      .tabs {
        display: flex;
        gap: 4px;
        padding: 4px;
        border-radius: 999px;
        background: var(--z-bg);
        border: 1px solid var(--z-border);
      }
      .tabs button {
        min-height: 36px;
        padding: 0 16px;
        border: 0;
        border-radius: 999px;
        background: transparent;
        color: var(--z-text);
        font: inherit;
        font-size: 14px;
        cursor: pointer;
      }
      .tabs button.on {
        background: var(--z-text);
        color: var(--z-on-text);
        font-weight: 600;
      }
      .tabs button:focus-visible,
      .plot:focus-visible {
        outline: 2px solid var(--z-charge);
        outline-offset: 2px;
      }
      .prices {
        display: flex;
        flex-wrap: wrap;
        border: 1px solid var(--z-border);
        border-radius: 12px;
        overflow: hidden;
      }
      .cell {
        flex: 1 1 220px;
        padding: 12px 16px;
        display: flex;
        flex-direction: column;
        gap: 2px;
        border-left: 1px solid var(--z-border);
        margin-left: -1px;
      }
      .cell.now {
        flex: 1 1 150px;
        background: var(--z-bg);
      }
      .cap {
        font-size: 12px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: var(--z-muted);
      }
      .value {
        font-family: var(--z-font-head);
        font-size: 22px;
        font-weight: 700;
        font-variant-numeric: tabular-nums;
      }
      .value.small {
        font-size: 18px;
      }
      .sub {
        font-size: 13px;
        color: var(--z-muted);
        font-variant-numeric: tabular-nums;
      }
      .note {
        margin: 0;
        padding: 10px 14px;
        border-radius: 10px;
        background: var(--z-info-bg);
        font-size: 14px;
        line-height: 1.5;
      }
      .note.warn {
        background: var(--z-warn-bg);
        color: var(--z-warn-text);
      }
      .empty {
        margin: 0;
        color: var(--z-muted);
      }
      .scroll {
        overflow-x: auto;
        overflow-y: visible;
      }
      .chart {
        position: relative;
        padding: 26px 44px 0 52px;
      }
      .axis {
        position: absolute;
        top: 26px;
        height: var(--z-plot-h, 220px);
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        font-size: 12px;
        color: var(--z-muted);
        font-variant-numeric: tabular-nums;
      }
      .axis.left {
        left: 0;
        width: 46px;
        text-align: right;
      }
      .axis.right {
        right: 0;
        width: 40px;
        white-space: nowrap;
      }
      .plot {
        position: relative;
        height: var(--z-plot-h, 220px);
        border-bottom: 1px solid var(--z-border);
        touch-action: pan-x;
      }
      .grid {
        position: absolute;
        left: 0;
        right: 0;
        border-top: 1px dashed var(--z-border);
      }
      .zero {
        position: absolute;
        left: 0;
        right: 0;
        border-top: 1px solid var(--z-muted);
      }
      .bar {
        position: absolute;
        box-sizing: border-box;
        border-left: 0.5px solid var(--z-card);
        background: var(--bar, var(--z-bar));
      }
      .bar.past {
        opacity: 0.4;
      }
      .fline {
        fill: none;
        stroke: var(--z-text);
        stroke-width: 1.5px;
        stroke-dasharray: 4 3;
        vector-effect: non-scaling-stroke;
      }
      .fband {
        fill: var(--z-text);
        opacity: 0.08;
        stroke: none;
      }
      .fcline {
        margin: -4px 2px 0;
        font-size: 12px;
        line-height: 1.5;
        color: var(--z-muted);
        font-variant-numeric: tabular-nums;
      }
      .fcline b {
        color: var(--z-text);
        font-weight: 600;
      }
      .fcline .src {
        font-size: 9px;
        opacity: 0.8;
      }
      .bar.ind {
        /* Forecast quarters: the same colour, fainter (no stripes; the dashed line shows the forecast). */
        opacity: 0.45;
      }
      .bar.cur {
        background: var(--z-text);
        opacity: 1;
      }
      .bar.focus {
        background: var(--z-charge);
        opacity: 1;
      }
      svg {
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
        overflow: visible;
        pointer-events: none;
      }
      .halo,
      .soc {
        fill: none;
        stroke-linejoin: round;
        vector-effect: non-scaling-stroke;
      }
      .halo {
        stroke: var(--z-card);
        stroke-width: 7;
      }
      .soc {
        stroke: var(--z-text);
        stroke-width: 3;
        stroke-dasharray: 6 5;
      }
      .soc.measured {
        stroke-dasharray: none;
        opacity: 0.7;
      }
      .split {
        position: absolute;
        top: -20px;
        bottom: 0;
        border-left: 1px solid var(--z-border);
      }
      .dayname {
        position: absolute;
        top: -22px;
        font-size: 12px;
        font-weight: 600;
        color: var(--z-muted);
        white-space: nowrap;
      }
      .mark {
        position: absolute;
        transform: translateX(-50%);
        padding: 2px 8px;
        border-radius: 999px;
        background: var(--z-card);
        border: 1px solid var(--z-border);
        font-size: 11px;
        font-weight: 600;
        white-space: nowrap;
        font-variant-numeric: tabular-nums;
        pointer-events: none;
      }
      .nowline {
        position: absolute;
        top: -8px;
        bottom: 0;
        border-left: 2px solid var(--z-text);
        pointer-events: none;
      }
      .nowpill {
        position: absolute;
        top: -26px;
        transform: translateX(-50%);
        padding: 2px 8px;
        border-radius: 999px;
        background: var(--z-text);
        color: var(--z-on-text);
        font-size: 11px;
        font-weight: 600;
        pointer-events: none;
      }
      .tip {
        position: absolute;
        top: 8px;
        z-index: 2;
        min-width: 170px;
        padding: 10px 12px;
        border-radius: 10px;
        background: var(--z-card);
        border: 1px solid var(--z-border);
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.12);
        display: flex;
        flex-direction: column;
        gap: 2px;
        font-size: 13px;
        font-variant-numeric: tabular-nums;
        pointer-events: none;
      }
      .band {
        display: flex;
        height: 14px;
        margin-top: 6px;
        border-radius: 4px;
        overflow: hidden;
        background: var(--z-track);
      }
      .seg + .seg {
        /* A subtle edge between the blocks instead of patterns. */
        box-shadow: inset 1px 0 0 var(--z-card);
      }
      .seg.past {
        opacity: 0.4;
      }
      .neg {
        position: absolute;
        background: var(--z-red, #d64545);
        opacity: 0.8;
        border-radius: 0 0 2px 2px;
      }
      .neg.past {
        opacity: 0.35;
      }
      .cut {
        position: absolute;
        bottom: 2px;
        width: 10px;
        height: 10px;
        margin-left: -5px;
        border-radius: 2px;
        background:
          linear-gradient(
            135deg,
            transparent 42%,
            var(--z-red, #d64545) 42% 58%,
            transparent 58%
          ),
          var(--z-solar);
        opacity: 0.9;
      }
      .negtext {
        color: var(--z-red, #d64545);
        font-weight: 600;
      }
      .negnote {
        display: flex;
        flex-wrap: wrap;
        gap: 6px 12px;
        align-items: center;
      }
      button.link {
        border: 0;
        background: none;
        padding: 0;
        font: inherit;
        font-weight: 700;
        color: inherit;
        text-decoration: underline;
        cursor: pointer;
      }
      .runlane {
        position: relative;
        margin-top: 4px;
      }
      .run {
        position: absolute;
        height: 16px;
        border-radius: 5px;
        background: color-mix(in srgb, var(--z-charge) 22%, transparent);
        border: 1px solid color-mix(in srgb, var(--z-charge) 60%, transparent);
        color: var(--z-text);
        font-size: 10.5px;
        line-height: 14px;
        padding: 0 4px;
        overflow: hidden;
        white-space: nowrap;
        text-overflow: ellipsis;
        box-sizing: border-box;
      }
      .sunlane {
        display: flex;
        align-items: flex-end;
        height: 18px;
        margin-top: 2px;
        border-radius: 3px;
        overflow: hidden;
        background: var(--z-track);
      }
      .sq {
        flex: 1 1 0;
        height: 100%;
        display: flex;
        align-items: flex-end;
      }
      .sq i {
        display: block;
        width: 100%;
        background: var(--z-solar);
      }
      .sq i.fut {
        opacity: 0.55;
      }
      .sq i.over {
        background: var(--z-solar-over);
      }
      .ticks {
        position: relative;
        height: 22px;
      }
      .ticks span {
        position: absolute;
        top: 5px;
        transform: translateX(-50%);
        font-size: 11px;
        color: var(--z-muted);
        white-space: nowrap;
        font-variant-numeric: tabular-nums;
      }
      .ticks span:first-child {
        transform: none;
      }
      .legend {
        display: flex;
        flex-wrap: wrap;
        gap: 8px 16px;
        font-size: 13px;
        color: var(--z-muted);
      }
      .li {
        display: inline-flex;
        align-items: center;
        gap: 6px;
      }
      .sw {
        width: 14px;
        height: 14px;
        border-radius: 3px;
        display: inline-block;
      }
      .line {
        width: 18px;
        border-top: 3px dashed var(--z-text);
        display: inline-block;
      }
      .line.solid {
        border-top-style: solid;
        opacity: 0.7;
      }
      @media (max-width: 700px) {
        .card {
          padding: 16px;
        }
        /* Scroll sideways; the chart starts 2 hours before now (see updated()). */
        .chart {
          min-width: 680px;
        }
        .chart.wide {
          min-width: 1300px;
        }
        /* A dashboard card fits its column: no scrolling. */
        .card.embedded .chart,
        .card.embedded .chart.wide {
          min-width: 0;
        }
      }
    `];
	}
};
q([A({ attribute: !1 })], J.prototype, "view", void 0), q([A({ attribute: !1 })], J.prototype, "uiLang", void 0), q([A()], J.prototype, "locale", void 0), q([A()], J.prototype, "timeZone", void 0), q([A({ type: Boolean })], J.prototype, "narrow", void 0), q([A({ attribute: !1 })], J.prototype, "runs", void 0), q([A({ type: Boolean })], J.prototype, "embedded", void 0), q([A({ attribute: !1 })], J.prototype, "opts", void 0), q([A({ attribute: !1 })], J.prototype, "period", void 0), q([j()], J.prototype, "sel", void 0), q([j()], J.prototype, "fcInfo", void 0), J = q([M("zephyr-prices-plan")], J);
// src/set-edit.ts
var Y = class extends k {
	constructor(...e) {
		super(...e), this.uiLang = "en", this.locale = "en", this.draftName = "", this.draftPhase = null, this.draftGroup = null, this.draftCycles = "", this.busy = !1, this.editError = null, this.copied = !1, this.forId = null;
	}
	connectedCallback() {
		super.connectedCallback(), window.clearInterval(this.liveTimer), this.liveTimer = window.setInterval(() => void this.reload?.(), 3e3);
	}
	disconnectedCallback() {
		super.disconnectedCallback(), window.clearInterval(this.liveTimer);
	}
	willUpdate(e) {
		e.has("set") && this.set && this.set.id !== this.forId && (this.forId = this.set.id, this.draftName = this.set.name ?? "", this.draftPhase = this.set.phase ?? null, this.draftGroup = this.set.group ?? null, this.draftCycles = this.set.cycles_before == null ? "" : String(this.set.cycles_before).replace(".", this.locale.startsWith("nl") ? "," : "."), this.editError = null, this.copied = !1);
	}
	firstUpdated() {
		this.renderRoot.querySelector("#se-name")?.focus();
	}
	tr(e, t = {}) {
		return N(this.uiLang, e, t);
	}
	close() {
		this.dispatchEvent(new CustomEvent("close"));
	}
	cyclesValue() {
		let e = this.draftCycles.trim().replace(",", ".");
		if (!e) return null;
		let t = Number(e);
		return Number.isFinite(t) && t >= 0 && t <= 1e5 ? t : NaN;
	}
	async saveEdit() {
		if (!this.set || !this.save) return;
		let e = this.cyclesValue();
		if (!Number.isNaN(e)) {
			this.busy = !0, this.editError = null;
			try {
				await this.save([{
					id: this.set.id,
					name: this.draftName.trim() || null,
					phase: this.draftPhase,
					group: this.draftGroup,
					..."cycles_before" in this.set ? { cycles_before: e } : {}
				}]), await this.reload?.(), this.close();
			} catch (e) {
				this.editError = e?.message ?? String(e);
			} finally {
				this.busy = !1;
			}
		}
	}
	render() {
		let e = this.set;
		if (!e) return C``;
		let t = Ct(e, this.uiLang);
		return C`<div
      class="overlay"
      @click=${(e) => {
			e.target === e.currentTarget && !this.busy && this.close();
		}}
      @keydown=${(e) => {
			e.key === "Escape" && !this.busy && this.close();
		}}
    >
      <div
        class="dialog card"
        role="dialog"
        aria-modal="true"
        aria-labelledby="se-title"
      >
        <div class="head">
          <h2 id="se-title">${this.tr("sets.edit_title", { name: t })}</h2>
          <button
            type="button"
            class="x"
            aria-label=${this.tr("sets.close")}
            @click=${() => this.close()}
          >
            ×
          </button>
        </div>
        <div class="form">
          <label for="se-name">${this.tr("sets.name")}</label>
          <div class="namebox">
            <input
              id="se-name"
              type="text"
              maxlength="30"
              placeholder=${this.tr("sets.set", { n: e.number })}
              .value=${this.draftName}
              ?disabled=${this.busy}
              @input=${(e) => this.draftName = e.target.value}
            />
            <span class="count">${this.draftName.length}/30</span>
          </div>
          <span class="lab">${this.tr("sets.phase")}</span>
          <div class="seg" role="group" aria-label=${this.tr("sets.phase")}>
            ${[
			"L1",
			"L2",
			"L3",
			null
		].map((e) => C`<button
                  type="button"
                  class=${this.draftPhase === e ? "on" : ""}
                  aria-pressed=${this.draftPhase === e ? "true" : "false"}
                  ?disabled=${this.busy}
                  @click=${() => this.draftPhase = e}
                >
                  ${e ?? this.tr("sets.phase_dont_know")}
                </button>`)}
          </div>
          <span class="lab">${this.tr("sets.group")}</span>
          <div>
            <div class="seg" role="group" aria-label=${this.tr("sets.group")}>
              ${[
			null,
			"A",
			"B",
			"C",
			"D"
		].map((e) => C`<button
                    type="button"
                    class=${this.draftGroup === e ? "on" : ""}
                    aria-pressed=${this.draftGroup === e ? "true" : "false"}
                    ?disabled=${this.busy}
                    @click=${() => this.draftGroup = e}
                  >
                    ${e ?? this.tr("sets.group_by_phase")}
                  </button>`)}
            </div>
            <p class="hint">
              ${this.tr(this.draftGroup ? "sets.group_hint_own" : "sets.group_hint_phase", { group: this.draftGroup ?? "" })}
            </p>
          </div>
          ${"cycles_before" in e ? C`<label for="se-cycles"
                    >${this.tr("sets.cycles_before")}</label
                  >
                  <div>
                    <div class="namebox cycles">
                      <input
                        id="se-cycles"
                        type="text"
                        inputmode="decimal"
                        placeholder="0"
                        .value=${this.draftCycles}
                        ?disabled=${this.busy}
                        aria-describedby="se-cycles-help"
                        @input=${(e) => this.draftCycles = e.target.value}
                      />
                    </div>
                    ${Number.isNaN(this.cyclesValue()) ? C`<p class="cyhelp err" role="alert">
                            ${this.tr("sets.cycles_before_bad")}
                          </p>` : C`<p class="cyhelp muted" id="se-cycles-help">
                            ${this.tr("sets.cycles_before_help")}
                          </p>`}
                  </div>` : T}
        </div>
        <div class="ident">
          <h3>${this.tr("sets.recognise")}</h3>
          <dl>
            <dt>${this.tr("sets.model")}</dt>
            <dd>
              ${e.model}${e.packs.length ? ` · ${this.tr(e.packs.length === 1 ? "sets.packs_1" : "sets.packs_n", { n: e.packs.length })}` : ""}
            </dd>
            <dt>${this.tr("sets.serial")}</dt>
            <dd>
              <span class="mono">${e.serial ?? "–"}</span>
              ${e.serial ? C`<button
                      type="button"
                      class="small ghost"
                      @click=${async () => {
			try {
				await navigator.clipboard.writeText(e.serial ?? ""), this.copied = !0;
			} catch {
				this.copied = !1;
			}
		}}
                    >
                      ${this.tr(this.copied ? "sets.copied" : "sets.copy")}
                    </button>` : T}
            </dd>
            <dt>${this.tr("sets.ip")}</dt>
            <dd class="mono">${e.host ?? "–"}</dd>
            <dt>${this.tr("sets.power_now")}</dt>
            <dd>
              <b
                >${e.power_w === null ? "–" : L(e.power_w, this.locale)}</b
              >
              <span class="live"><i></i>${this.tr("sets.live")}</span>
            </dd>
          </dl>
          <p class="muted small">${this.tr("sets.recognise_help")}</p>
        </div>
        ${this.editError ? C`<p class="err" role="alert">${this.editError}</p>` : T}
        <div class="actions">
          <button
            type="button"
            class="ghost"
            ?disabled=${this.busy}
            @click=${() => this.close()}
          >
            ${this.tr("sets.cancel")}
          </button>
          <button
            type="button"
            class="primary"
            ?disabled=${this.busy || Number.isNaN(this.cyclesValue())}
            @click=${() => void this.saveEdit()}
          >
            ${this.tr("sets.save")}
          </button>
        </div>
      </div>
    </div>`;
	}
	static {
		this.styles = o`
    .hint {
      margin: 4px 0 0;
      color: var(--z-muted);
      font-size: 12.5px;
    }
    :host {
      color: var(--z-text);
      font-family: var(--z-font);
    }
    .card {
      padding: 20px 24px;
      border: 1px solid var(--z-border);
      border-radius: 16px;
      background: var(--z-card);
    }
    .head {
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 8px 12px;
    }
    h2 {
      font-family: var(--z-font-head);
      font-size: 20px;
    }
    .muted {
      color: var(--z-muted);
      font-size: 13px;
    }
    .small {
      font-size: 12px;
    }
    .overlay {
      position: fixed;
      inset: 0;
      z-index: 10;
      display: grid;
      place-items: center;
      padding: 16px;
      background: rgb(0 0 0 / 55%);
    }
    .dialog {
      width: min(560px, 100%);
      max-height: calc(100vh - 32px);
      overflow: auto;
    }
    .dialog h2 {
      margin: 0;
    }
    .dialog .x {
      border: 0;
      background: none;
      color: var(--z-muted);
      font-size: 22px;
      cursor: pointer;
    }
    .form,
    .ident dl {
      display: grid;
      grid-template-columns: 140px 1fr;
      gap: 12px 14px;
      align-items: center;
      margin: 16px 0 0;
      font-size: 13px;
    }
    .form label,
    .form .lab,
    .ident dt {
      color: var(--z-muted);
    }
    .ident dd {
      margin: 0;
    }
    .namebox {
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 0 10px;
      border: 1px solid var(--z-border);
      border-radius: 10px;
      background: var(--z-card);
    }
    .namebox input {
      flex: 1;
      min-width: 0;
      padding: 9px 0;
      border: 0;
      background: none;
      color: var(--z-text);
      font: inherit;
      outline: none;
    }
    .namebox:focus-within {
      border-color: var(--z-charge);
    }
    .toplab {
      align-self: start;
      padding-top: 9px;
    }
    .namebox.cycles {
      width: 120px;
    }
    .cyhelp {
      margin: 6px 0 0;
      font-size: 13px;
    }
    .cyhelp.err {
      color: var(--z-warn-text);
    }
    .count {
      color: var(--z-muted);
      font-size: 12px;
    }
    .seg {
      display: inline-flex;
      flex-wrap: wrap;
      width: fit-content;
      padding: 3px;
      border-radius: 999px;
      background: var(--z-track);
    }
    .seg button {
      min-height: 30px;
      padding: 0 14px;
      border: 0;
      border-radius: 999px;
      background: none;
      color: var(--z-text);
      font: inherit;
      cursor: pointer;
    }
    .seg button.on {
      background: var(--z-text);
      color: var(--z-on-text);
      font-weight: 600;
    }
    .ident {
      margin-top: 16px;
      padding-top: 12px;
      border-top: 1px solid var(--z-border);
    }
    .ident h3 {
      margin: 0;
      color: var(--z-muted);
      font-size: 12px;
      letter-spacing: 0.05em;
      text-transform: uppercase;
    }
    .ident dl {
      gap: 8px 14px;
      margin-top: 8px;
    }
    .mono {
      font-family: ui-monospace, monospace;
    }
    .live {
      margin-left: 8px;
      color: var(--z-muted);
      font-size: 12px;
    }
    .live i {
      display: inline-block;
      width: 7px;
      height: 7px;
      margin-right: 5px;
      border-radius: 50%;
      background: var(--z-export);
    }
    .actions {
      display: flex;
      justify-content: flex-end;
      gap: 8px;
      margin-top: 16px;
    }
    .actions button,
    .ident button {
      min-height: 36px;
      padding: 0 14px;
      border: 1px solid var(--z-border);
      border-radius: 10px;
      background: none;
      color: var(--z-text);
      font: inherit;
      cursor: pointer;
    }
    .ident button.small {
      min-height: 26px;
      margin-left: 6px;
      padding: 0 8px;
      font-size: 12px;
    }
    .actions button.primary {
      border-color: var(--z-text);
      background: var(--z-text);
      color: var(--z-on-text);
      font-weight: 600;
    }
    .err {
      color: var(--z-warn-text);
      font-size: 13px;
    }
    @media (max-width: 520px) {
      .form,
      .ident dl {
        grid-template-columns: 1fr;
        gap: 4px;
      }
    }
  `;
	}
};
q([A({ attribute: !1 })], Y.prototype, "set", void 0), q([A({ attribute: !1 })], Y.prototype, "uiLang", void 0), q([A()], Y.prototype, "locale", void 0), q([A({ attribute: !1 })], Y.prototype, "save", void 0), q([A({ attribute: !1 })], Y.prototype, "reload", void 0), q([j()], Y.prototype, "draftName", void 0), q([j()], Y.prototype, "draftPhase", void 0), q([j()], Y.prototype, "draftGroup", void 0), q([j()], Y.prototype, "draftCycles", void 0), q([j()], Y.prototype, "busy", void 0), q([j()], Y.prototype, "editError", void 0), q([j()], Y.prototype, "copied", void 0), Y = q([M("zephyr-set-edit")], Y);
// src/sets.ts
function xt(e, t) {
	let n = e.filter((e) => e.online).map((e) => e.power_limits?.[t]?.reported).filter((e) => typeof e == "number");
	return n.length ? n.reduce((e, t) => e + t, 0) : null;
}
function St(e, t) {
	if (!e) return !1;
	let n = Date.parse(e);
	return Number.isFinite(n) && t - n < 864e5 && t >= n;
}
function Ct(e, t) {
	return (e.name ?? "").trim() || N(t, "sets.set", { n: e.number });
}
function wt(e) {
	let t = {};
	for (let n of e?.sets ?? []) {
		let e = (n.name ?? "").trim();
		e && (t[n.number] = e);
	}
	return t;
}
function Tt(e) {
	let t = (e ?? "").trim();
	return t.length >= 4 ? `…${t.slice(-4)}` : null;
}
function Et(e) {
	return [
		"L1",
		"L2",
		"L3",
		"?"
	].map((t) => ({
		phase: t,
		sets: e.filter((e) => (e.phase ?? "?") === t)
	})).filter((e) => e.sets.length);
}
function Dt(e) {
	return (e ?? "").replace(/^SolarFlow\s+/i, "").trim() || null;
}
function Ot(e, t) {
	if (!t.online || t.power_w === null || Math.abs(t.power_w) < 100 || e.state !== 0 || Math.abs(e.power_w) >= 10) return 0;
	let n = t.limits?.min ?? 10, r = t.limits?.max ?? 100;
	return t.power_w < 0 ? e.soc > n + 3 ? -1 : 0 : +(e.soc < r - 3);
}
function kt(e, t, n, r) {
	return e.built_in ? Dt(r) ?? N(n, "sets.built_in") : e.model ? t.filter((t) => t.model === e.model).length > 1 ? `${e.model} ${e.number}` : e.model : N(n, "sets.pack", { n: e.index + 1 });
}
function At(e, t) {
	let n = Math.max(.5, ...e.map((e) => Math.max(e.solar_battery + e.grid_battery, e.battery_house + e.battery_grid))), r = (e) => Math.round(Math.max(e, 0) / n * t * 10) / 10;
	return e.map((e) => ({
		solar: r(e.solar_battery),
		grid: r(e.grid_battery),
		house: r(e.battery_house),
		export: r(e.battery_grid)
	}));
}
function jt(e) {
	return e == null || Number.isNaN(e) ? null : e < 20 ? "low" : e < 50 ? "mid" : "good";
}
function Mt(e) {
	return e == null || Number.isNaN(e) ? null : e < 5 ? "cold" : e < 45 ? "normal" : e < 50 ? "warm" : "hot";
}
function Nt(e) {
	return `width:${e}%;background:linear-gradient(90deg,var(--z-soc-low,#e06c6c) 0%,var(--z-soc-low,#e06c6c) 10%,var(--z-soc-mid,#e3c45a) 35%,var(--z-soc-good,#5fb37f) 65%,var(--z-soc-good,#5fb37f) 100%);background-size:${100 / Math.max(e, 1) * 100}% 100%`;
}
var Pt = (e) => e <= 30 ? "good" : e <= 100 ? "balancing" : "imbalance";
function Ft(e) {
	let t = e.flatMap((e) => e.packs), n = t.map((e) => e.soc), r = e.map((e) => e.enclosure_temp).filter((e) => e !== null), i = null;
	for (let e of t) e.cell_judged && e.cell_delta_mv !== null && e.cell_status !== null && (!i || e.cell_delta_mv > i.mv) && (i = {
		pack: e,
		mv: e.cell_delta_mv,
		status: e.cell_status
	});
	let a = null, o = t[0]?.history.map((e) => e.day) ?? [];
	for (let e = o.length - 1; e >= 0 && !a; e--) {
		let n = t.map((t) => t.history[e]?.max_mv).filter((e) => e != null);
		if (n.length) {
			let t = Math.max(...n);
			a = {
				day: o[e],
				mv: t,
				status: Pt(t)
			};
		}
	}
	let s = null;
	for (let e of t) {
		let t = e.history.filter((e) => e.status === "imbalance");
		if (!t.length) continue;
		let n = t[t.length - 1];
		(!s || t.length > s.days) && (s = {
			pack: e,
			days: t.length,
			lastDay: n.day,
			mv: n.max_mv
		});
	}
	let c = [], l = null;
	for (let e of t) {
		let t = e.history[e.history.length - 1];
		for (let n of [
			t?.low_mv,
			t?.high_mv,
			t?.max_mv,
			e.cell_delta_mv
		]) n != null && c.push(n);
		t?.max_mv !== null && t?.max_mv !== void 0 && (l = Math.max(l ?? 0, t.max_mv));
	}
	let u = i?.mv ?? null, d = l === null && u === null ? null : Math.max(l ?? 0, u ?? 0), f = c.length ? {
		low: Math.min(...c),
		high: Math.max(...c),
		status: d === null ? null : Pt(d)
	} : null, ee = t.some((e) => e.history.some((e) => e.max_mv !== null));
	return {
		packs: t.length,
		online: e.every((e) => e.online),
		socMin: n.length ? Math.min(...n) : null,
		socMax: n.length ? Math.max(...n) : null,
		inverter: r.length ? Math.max(...r) : null,
		now: i,
		lastDay: a,
		imbalance: s,
		today: f,
		notFull: !i && !ee,
		offline: e.filter((e) => !e.online)
	};
}
var X = class extends k {
	constructor(...e) {
		super(...e), this.uiLang = "en", this.locale = "en", this.timeZone = "UTC", this.admin = !1, this.openSet = null, this.limitTip = null, this.editing = null;
	}
	openEdit(e) {
		this.editing = e.id;
	}
	tr(e, t = {}) {
		return N(this.uiLang, e, t);
	}
	num(e, t = 0) {
		return new Intl.NumberFormat(this.locale, {
			minimumFractionDigits: t,
			maximumFractionDigits: t
		}).format(e);
	}
	render() {
		let e = this.view;
		if (!e) return C`<div class="card skeleton" aria-hidden="true"></div>`;
		if (!e.sets.length) return C`<section class="card">
        <p class="text">${this.tr("sets.none")}</p>
      </section>`;
		let t = Ft(e.sets), n = e.sets.length > 1, r = n ? e.sets.find((e) => e.id === this.openSet) : void 0, i = e.sets.find((e) => e.id === this.editing);
		return C`
      ${this.renderSummary(t)}
      ${n ? C`${this.renderPhases(e.sets)} ${this.renderTotal(e.sets)}
              <div class="grid">
                ${e.sets.map((e) => this.renderCompact(e))}
              </div>
              ${r ? C`<div class="row">
                      ${this.renderSet(r, e.sets.length)}
                      ${this.renderPacks(r)}
                    </div>` : T}` : e.sets.map((t) => C`<div class="row">
                  ${this.renderSet(t, e.sets.length)} ${this.renderPacks(t)}
                </div>`)}
      ${this.days ? this.renderDays(this.days) : T}
      ${e.sets.length === 1 ? this.renderActivity(e) : T}
      ${i ? C`<zephyr-set-edit
              .set=${i}
              .uiLang=${this.uiLang}
              .locale=${this.locale}
              .save=${this.save}
              .reload=${this.reload}
              @close=${() => this.editing = null}
            ></zephyr-set-edit>` : T}
    `;
	}
	stat(e, t, n = null) {
		return C`<div class="stat">
      <span class="cap">${e}</span
      ><span class="value ${n ? `t-${n}` : ""}">${t}</span>
    </div>`;
	}
	renderSummary(e) {
		let t = e.today, n = t ? `${t.low === t.high ? this.num(t.high) : `${this.num(t.low)}–${this.num(t.high)}`} mV${t.status ? ` · ${this.tr(`sets.cell.${t.status}`)}` : ""}` : "–";
		return C`<section
      class="card summary"
      aria-label=${this.tr("sets.summary")}
    >
      ${this.stat(this.tr("sets.batteries"), this.tr(e.online ? "sets.all_online" : "sets.some_offline", { n: e.packs }))}
      ${this.stat(this.tr("sets.soc_spread"), e.socMin === null ? "–" : e.socMin === e.socMax ? z(e.socMin, this.locale) : `${this.num(e.socMin)}–${z(e.socMax, this.locale)}`, jt(e.socMin))}
      ${this.stat(this.tr("sets.inverter"), e.inverter === null ? "–" : `${this.num(e.inverter)} °C`, Mt(e.inverter))}
      ${this.stat(this.tr("sets.cell_spread_today"), n)}
      ${this.view?.distributor_rank && (this.view.sets.length ?? 0) > 1 ? this.stat(this.tr("sets.rank"), this.tr("sets.rank_v", {
			deliver: this.view.distributor_rank.deliver.join(", "),
			charge: this.view.distributor_rank.charge.join(", ")
		})) : T}
      ${this.view?.sets.some((e) => e.calibration) ? this.stat(this.tr("sets.cal_stat"), this.tr("sets.cal_stat_v", { until: B(this.view.sets.find((e) => e.calibration).calibration.until, this.locale, this.timeZone) }), "warm") : T}
    </section>`;
	}
	renderName(e, t) {
		let n = Ct(e, this.uiLang), r = this.admin && this.save ? C`<button
            type="button"
            class="pen"
            aria-label=${this.tr("sets.edit_aria", { name: n })}
            @click=${(t) => {
			t.stopPropagation(), this.openEdit(e);
		}}
          >
            ✎
          </button>` : T;
		return t === "h2" ? C`<h2 class="nm">${n} ${r}</h2>` : C`<h3 class="nm">${n} ${r}</h3>`;
	}
	renderId(e) {
		let t = Tt(e.serial);
		return C`${e.model}${t ? ` · ${t}` : ""} ·
    ${this.badge(e.phase ?? null)}`;
	}
	badge(e) {
		let t = e ?? "?";
		return C`<span class="ph ${t === "?" ? "unk" : t}"
      >${t === "?" ? this.tr("sets.phase_unknown") : t}</span
    >`;
	}
	renderLimits(e) {
		let t = e.power_limits;
		if (!t || (this.view?.sets.length ?? 0) < 2) return this.renderBlocked(e);
		let n = this.limitTip === e.id, r = e.limit_previous, i = St(e.limit_changed_at, Date.now()) && r, a = (r) => {
			let i = t[r];
			if (i.reported === null) return T;
			let a = i.model !== null && i.reported > 0 && i.reported < i.model;
			return C`<span class=${i.reported === 0 ? "lim zero" : "lim"}
        >${this.tr(`sets.max_${r}`, { w: I(i.reported, this.locale) })}${a ? C` <span class="muted"
                  >${this.tr("sets.model_max", { w: I(i.model, this.locale) })}</span
                >
                <button
                  type="button"
                  class=${n ? "info on" : "info"}
                  aria-expanded=${n ? "true" : "false"}
                  aria-label=${this.tr("sets.limits_more")}
                  @click=${(t) => {
				t.stopPropagation(), this.limitTip = n ? null : e.id;
			}}
                >
                  i
                </button>` : T}</span
      >`;
		};
		return C`<div class="limits">
      ${a("charge")} ${a("deliver")}
      ${n ? C`<p class="more" role="note">
              ${this.tr("sets.limits_lower", { w: I(t.charge.reported ?? t.deliver.reported, this.locale) })}
            </p>` : T}
      ${this.renderBlocked(e)}
      ${i ? C`<span class="muted small"
              >${["charge", "deliver"].filter((e) => r?.[e] != null).map((t) => this.tr(`sets.limit_changed_${t}`, {
			time: B(e.limit_changed_at, this.locale, this.timeZone),
			w: I(r?.[t], this.locale)
		})).join(" · ")}</span
            >` : T}
    </div>`;
	}
	renderBlocked(e) {
		let t = e.power_limits;
		if (!t) return T;
		let n = ["charge", "deliver"].filter((e) => t[e].reported === 0);
		return n.length ? C`${n.map((e) => C`<span class="warnl">${this.tr(`sets.blocked_${e}`)}</span>`)}` : T;
	}
	renderTotal(e) {
		let t = xt(e, "charge"), n = xt(e, "deliver");
		if (t === null && n === null) return T;
		let r = this.fuseGroups ?? [];
		return C`<section class="card phases total">
      <b>${this.tr("sets.together")}</b>
      <span
        >${this.tr("sets.max_charge", { w: t === null ? "–" : I(t, this.locale) })}
        ·
        ${this.tr("sets.max_deliver", { w: n === null ? "–" : I(n, this.locale) })}</span
      >
      ${r.map((e) => C`<span class="fuse">${this.fuseText(e)}</span>`)}
    </section>`;
	}
	fuseText(e) {
		let [t, n] = e.name.split(":"), r = t === "group" ? this.tr("sets.fuse_group", { group: n }) : t === "phase" && n && n !== "?" ? this.tr("sets.fuse_phase", { phase: n }) : t === "phase" ? this.tr("sets.fuse_unknown") : this.tr("sets.fuse_all");
		return this.tr(e.default ? "sets.fuse_capped_default" : "sets.fuse_capped", {
			w: I(e.cap_w, this.locale),
			a: e.fuse_a,
			where: r,
			sets: e.sets.map((e) => {
				let t = this.view?.sets.find((t) => t.number === e);
				return t ? Ct(t, this.uiLang) : String(e);
			}).join(" + ")
		});
	}
	renderPhases(e) {
		let t = Et(e), n = t.some((e) => e.phase === "?");
		return C`<section
      class="card phases"
      aria-label=${this.tr("sets.phases")}
    >
      <b>${this.tr("sets.phases")}</b>
      ${t.map((e) => C`<span class="pg"
            >${this.badge(e.phase === "?" ? "?" : e.phase)}
            ${e.sets.map((e) => Ct(e, this.uiLang)).join(", ")}</span
          >`)}
      ${n ? C`<span class="warn">${this.tr("sets.phase_unknown_note")}</span>` : T}
    </section>`;
	}
	renderCompact(e) {
		let t = e.online ? e.calibration ? "calibrating" : e.status ?? "standby" : "offline", n = this.openSet === e.id, r = () => this.openSet = n ? null : e.id;
		return C`<article
      class=${`card compact${n ? " open" : ""}${e.online ? "" : " off"}`}
      role="button"
      tabindex="0"
      aria-expanded=${n ? "true" : "false"}
      @click=${r}
      @keydown=${(e) => {
			(e.key === "Enter" || e.key === " ") && (e.preventDefault(), r());
		}}
    >
      <div class="head">
        <div>
          ${this.renderName(e, "h3")}
          <span class="muted idl">${this.renderId(e)}</span>
        </div>
        <span class="heads"
          >${this.renderPref(e)}<span class="chip ${t}"
            >${this.tr(`sets.status.${t}`)}</span
          ></span
        >
      </div>
      <div class="crow">
        <span class="csoc t-${jt(e.soc) ?? "none"}"
          >${e.soc === null ? "–" : z(e.soc, this.locale)}</span
        >
        <span class="muted"
          >${e.power_w === null ? "–" : L(e.power_w, this.locale)}</span
        >
        ${this.renderAsked(e)}
        <span class="muted cmeta"
          >${this.tr(e.packs.length === 1 ? "sets.packs_1" : "sets.packs_n", { n: e.packs.length })}${e.capacity_kwh ? ` · ${R(e.capacity_kwh, this.locale)}` : ""}${e.enclosure_temp === null ? "" : ` · ${this.num(e.enclosure_temp)} °C`}</span
        >
      </div>
      <div class="bar thin" aria-hidden="true">
        <div class="fill" style=${Nt(e.soc ?? 0)}></div>
      </div>
      ${this.renderCalibration(e, !0)} ${this.renderBlocked(e)}
      ${this.renderDistBlocked(e)}
      ${e.distributor?.learned_start_s ? C`<p class="cstart muted">
              ${this.tr("sets.start_time")}:
              ${this.tr("sets.start_time_v", {
			cold: this.num(Math.round(e.distributor.learned_start_s.cold_s ?? 0)),
			awake: this.num(Math.round(e.distributor.learned_start_s.awake_s ?? 0))
		})}
            </p>` : T}
    </article>`;
	}
	renderAsked(e, t = !1) {
		let n = e.distributor;
		if (!n) return T;
		let r = n.setpoint === null || n.setpoint === void 0 ? "–" : L(n.setpoint, this.locale);
		return C`<span class="asked"
      ><i
        class=${n.active ? "dot on" : "dot"}
        title=${this.tr(n.active ? "sets.dist_active" : "sets.dist_rest")}
      ></i
      >${n.setpoint === null || n.setpoint === void 0 ? "" : `${t ? r : this.tr("sets.asked", { w: r })} · `}${this.tr(n.active ? "sets.dist_active" : "sets.dist_rest")}</span
    >`;
	}
	renderDistBlocked(e) {
		let t = e.distributor?.blocked_s ?? 0;
		return t <= 0 ? T : C`<p class="distnote" role="status">
      ${this.tr("sets.dist_blocked", { min: Math.max(1, Math.round(t / 60)) })}
    </p>`;
	}
	renderSet(e, t) {
		let n = e.soc ?? 0, r = e.online ? e.calibration ? "calibrating" : e.status ?? "standby" : "offline", i = (e, t, n = null) => C`<div>
        <dt>${e}</dt>
        <dd class=${n ? `t-${n}` : ""}>${t}</dd>
      </div>`, a = e.last_full ? qe(e.last_full, Date.now(), this.timeZone) ? `${this.tr("sets.today")} ${B(e.last_full, this.locale, this.timeZone)}` : V(e.last_full, this.locale, this.timeZone) : this.tr("sets.unknown");
		return C`<article class="card set">
      <div class="head">
        <div>
          ${this.renderName(e, "h2")}
          <span class="muted idl"
            >${this.badge(e.phase ?? null)}${e.packs.length ? ` · ${this.tr(e.packs.length === 1 ? "sets.packs_1" : "sets.packs_n", { n: e.packs.length })}` : ""}${e.capacity_kwh ? ` · ${R(e.capacity_kwh, this.locale)}` : ""}</span
          >
        </div>
        <span class="heads"
          >${this.renderPref(e)}<span class="chip ${r}"
            >${this.tr(`sets.status.${r}`)}</span
          ></span
        >
      </div>
      ${this.renderLimits(e)}
      ${e.soc === null ? C`<p class="text">${this.tr("battery.unknown")}</p>` : C`<div class="big-row">
                <span class="big t-${jt(n)}"
                  >${z(n, this.locale)}</span
                >
                ${e.energy_kwh !== null && e.capacity_kwh ? C`<span class="muted"
                        >${this.tr("battery.of", {
			energy: R(e.energy_kwh, this.locale),
			capacity: R(e.capacity_kwh, this.locale)
		})}</span
                      >` : T}
              </div>
              <div
                class="bar"
                role="meter"
                aria-valuemin="0"
                aria-valuemax="100"
                aria-valuenow=${Math.round(n)}
                aria-label=${this.tr("battery.title")}
              >
                <div class="fill" style=${Nt(n)}></div>
                ${e.limits?.min == null ? T : C`<div class="mark" style="left:${e.limits.min}%"></div>`}
                ${e.limits?.max == null ? T : C`<div class="mark" style="left:${e.limits.max}%"></div>`}
              </div>`}
      ${this.renderCalibration(e)}
      <dl>
        ${i(this.tr("sets.power"), e.power_w === null ? "–" : L(e.power_w, this.locale))}
        ${e.distributor ? C`<div>
                <dt>${this.tr("sets.asked_label")}</dt>
                <dd>${this.renderAsked(e, !0)}</dd>
              </div>` : T}
        ${e.solar_w ? i(this.tr("sets.solar"), L(e.solar_w, this.locale).replace("+", "")) : T}
        ${i(this.tr("sets.inverter"), e.enclosure_temp === null ? "–" : `${this.num(e.enclosure_temp)} °C`, Mt(e.enclosure_temp))}
        ${i(this.tr("sets.last_full"), a)}
        <div
          title=${e.relays_commanded_24h == null ? T : this.tr("sets.switches_tip", { n: e.relays_commanded_24h })}
        >
          <dt>${this.tr("sets.switches")}</dt>
          <dd>
            ${e.relays_24h == null ? "–" : this.tr("sets.switches_n", { n: e.relays_24h })}
          </dd>
        </div>
        ${i(this.tr("sets.limits"), e.limits?.min != null && e.limits?.max != null ? `${this.num(e.limits.min)}–${this.num(e.limits.max)} %` : "–")}
        ${e.distributor?.learned_start_s ? i(this.tr("sets.start_time"), this.tr("sets.start_time_v", {
			cold: this.num(Math.round(e.distributor.learned_start_s.cold_s ?? 0)),
			awake: this.num(Math.round(e.distributor.learned_start_s.awake_s ?? 0))
		})) : T}
      </dl>
      ${this.renderShortfall(e)} ${this.renderOffgrid(e)}
      ${this.renderDistBlocked(e)}
      <div class="foot">
        <span>${t >= 6 ? this.tr("sets.max_sets") : ""}</span>
        ${t < 6 ? C`<a class="button" href="/config/integrations/integration/zephyr">${this.tr("sets.add")}</a>` : T}
      </div>
    </article>`;
	}
	renderOffgrid(e) {
		let t = e.offgrid;
		if (!t) return T;
		let n = !!t.pending || !!t.shadow || !e.online, r = t.pending ?? t.mode, i = !t.pending && t.mode !== "off" && (t.power_w ?? 0) > 5, a = t.pending ? this.tr("sets.og.waiting") : t.mode === "off" ? this.tr("sets.og.off_now") : t.power_w === null ? "–" : this.tr("sets.og.power_now", { w: L(t.power_w, this.locale).replace("+", "") }), o = (t) => C`<button
        type="button"
        class=${r === t ? "on" : ""}
        aria-pressed=${r === t ? "true" : "false"}
        ?disabled=${n}
        @click=${() => {
			r !== t && this.setOffgrid?.(e.id, t);
		}}
      >
        ${this.tr(`sets.og.${t}`)}
      </button>`;
		return C`<div class="og">
      <div class="og-row">
        <div>
          <div class="og-title">${this.tr("sets.og.title")}</div>
          <div class="muted og-sub">
            ${t.mode === "eco" && !t.pending ? `${this.tr("sets.og.eco")} · ` : ""}${a}
          </div>
        </div>
        ${this.admin ? C`<div
                class="seg"
                role="group"
                aria-label=${this.tr("sets.og.title")}
              >
                ${o("on")}${o("off")}
              </div>` : C`<span class="chip">${this.tr(`sets.og.${t.mode}`)}</span>`}
      </div>
      ${t.failed_at && !t.pending ? C`<p class="og-note og-warn">
              ${this.tr("sets.og.failed", { state: this.tr(`sets.og.${t.mode}`).toLowerCase() })}
            </p>` : T}
      ${t.shadow ? C`<p class="og-note muted">${this.tr("sets.og.shadow")}</p>` : i ? C`<p class="og-note muted">${this.tr("sets.og.awake")}</p>` : T}
    </div>`;
	}
	renderShortfall(e) {
		let t = e.shortfall;
		if (!t) return T;
		let n = (e) => e === null ? "–" : (e / 1e3).toLocaleString(this.locale, {
			minimumFractionDigits: 1,
			maximumFractionDigits: 1
		}), r = (e) => [e.inv_temp_max_c === null ? "" : this.tr("sets.sf.inv", { c: this.num(Math.round(e.inv_temp_max_c)) }), e.pack_temp_max_c === null ? "" : this.tr("sets.sf.pack", { c: this.num(Math.round(e.pack_temp_max_c)) })].filter(Boolean).join(", "), i = (e) => e.cause === "heat" ? this.tr("sets.sf.cause_heat", { temps: r(e) }) : this.tr(`sets.sf.cause_${e.cause}`), a = t.active;
		if (a) {
			let t = e.power_w === null ? a.mean_w : Math.abs(e.power_w);
			return C`<div class="sf">
        <div class="sf-title">
          ${this.tr(`sets.sf.now_${a.direction}`, {
				w: n(t),
				limit: n(a.cause === "stuck" && a.asked_w ? a.asked_w : a.limit_w),
				since: B(a.start, this.locale, this.timeZone)
			})}
        </div>
        <div>${i(a)}</div>
        <div class="muted">
          ${this.tr(a.cause === "heat" ? "sets.sf.holds_heat" : "sets.sf.holds")}
        </div>
      </div>`;
		}
		let o = t.periods.at(-1);
		return !t.shortfall_24h || !o ? T : C`<p class="sf-past muted">
      ${this.tr(t.shortfall_24h === 1 ? "sets.sf.past_1" : "sets.sf.past_n", { n: t.shortfall_24h })}
      ${this.tr("sets.sf.last", {
			from: B(o.start, this.locale, this.timeZone),
			until: o.end ? B(o.end, this.locale, this.timeZone) : "…",
			mean: n(o.mean_w),
			limit: n(o.limit_w),
			cause: this.tr(`sets.sf.short_${o.cause}`)
		})}
    </p>`;
	}
	renderPref(e) {
		return !this.view?.sets.some((e) => e.preferred) || this.view.sets.length < 2 ? T : e.preferred ? C`<span class="pref on" title=${this.tr("sets.pref_title")}
          >★ ${this.tr("sets.pref_first")}</span
        >` : C`<span class="pref">${this.tr("sets.pref_after")}</span>`;
	}
	renderCalibration(e, t = !1) {
		let n = e.calibration;
		if (!n) return T;
		let r = Date.parse(n.since), i = Date.parse(n.until), a = i > r ? Math.min(1, Math.max(0, (Date.now() - r) / (i - r))) : 0, o = (e) => B(e, this.locale, this.timeZone);
		return t ? C`<p class="cal small">
        ${this.tr("sets.cal_short", { until: o(n.until) })}
      </p>` : C`<div class="cal" role="status">
      <div class="cal-title">
        ${this.tr("sets.calibrating_since", { since: o(n.since) })}
      </div>
      <div class="cal-bar" aria-hidden="true">
        <div style=${`width:${(a * 100).toFixed(1)}%`}></div>
      </div>
      <div class="cal-ends muted">
        <span>${o(n.since)}</span
        ><span>${this.tr("sets.cal_latest", { until: o(n.until) })}</span>
      </div>
      <p class="muted">${this.tr("sets.cal_what")}</p>
    </div>`;
	}
	renderPacks(e) {
		return e.packs.length ? C`<section
      class="card packs"
      aria-label=${this.tr("sets.in_set")}
    >
      <div class="head">
        <h2>${this.tr("sets.in_set")}</h2>
        <span class="muted">${this.tr("sets.pack_power_note")}</span>
      </div>
      ${e.calibration ? C`<p class="muted calpacks">
              ${this.tr("sets.calibrating_packs")}
            </p>` : T}
      <div class="grid">
        ${e.packs.map((t) => {
			let n = t.cell_status, r = Ot(t, e);
			return C`<div class="pack ${e.online ? "" : "off"}">
            <div class="ph">
              <strong>${kt(t, e.packs, this.uiLang, e.model)}</strong
              ><span class="muted"
                >${t.capacity_kwh ? R(t.capacity_kwh, this.locale, 2) : this.tr("sets.unknown_type")}</span
              >
            </div>
            <div class="big-row">
              <span class="mid t-${jt(t.soc)}"
                >${z(t.soc, this.locale)}</span
              >
              ${t.energy_kwh === null ? T : C`<span class="muted">${R(t.energy_kwh, this.locale, 2)}</span>`}
            </div>
            <div class="bar thin">
              <div class="fill" style=${Nt(t.soc)}></div>
            </div>
            <dl>
              <div>
                <dt>${this.tr("sets.power")}</dt>
                <dd>
                  ${L(t.power_w, this.locale)}
                  ${r ? C`<span
                          class="tag imbalance"
                          title=${this.tr(r < 0 ? "sets.pack_idle_deliver" : "sets.pack_idle_charge")}
                          >${this.tr("sets.pack_idle")}</span
                        >` : T}
                </dd>
              </div>
              <div>
                <dt>${this.tr("sets.temp")}</dt>
                <dd class="t-${Mt(t.temp) ?? "none"}">
                  ${t.temp === null ? "–" : `${this.num(t.temp)} °C`}
                </dd>
              </div>
              <div>
                <dt>${this.tr("sets.cells")}</dt>
                <dd>
                  ${t.cell_min_v === null || t.cell_max_v === null ? "–" : `${this.num(t.cell_min_v, 2)}–${this.num(t.cell_max_v, 2)} V`}
                </dd>
              </div>
              <div>
                <dt>${this.tr("sets.cell_delta")}</dt>
                <dd class="delta">
                  ${t.cell_delta_mv === null ? "–" : `${this.num(t.cell_delta_mv)} mV`}
                  ${n ? C`<span class="tag ${n}"
                          >${this.tr(`sets.cell.${n}`)}</span
                        >` : t.cell_delta_mv === null ? T : C`<span
                            class="tag none"
                            title=${this.tr("sets.not_judged_title")}
                            >${this.tr("sets.not_judged")}</span
                          >`}
                </dd>
              </div>
            </dl>
          </div>`;
		})}
      </div>
      <p class="text small">${this.tr("sets.cell_note")}</p>
    </section>` : C``;
	}
	renderDays(e) {
		let t = At(e.days, 80), n = (e) => this.num(e, 1), r = e.days[e.days.length - 1]?.date, i = (t, n, r) => C`<div class="tr" role="row">
        <span role="rowheader" class="rh"
          >${t}${n ? C`<small>${n}</small>` : T}</span
        >
        ${e.days.map((e) => {
			let t = e.quarters ? r(e) : "–";
			return C`<span
            role="cell"
            class="cell val ${t === "–" ? "empty" : ""}"
            >${t}</span
          >`;
		})}
      </div>`, a = e.week, o = e.days[0]?.date, s = (e) => V(`${e}T12:00:00Z`, this.locale, this.timeZone), c = [
			this.tr("sets.days_week_charged", {
				kwh: n(a.charged),
				solar: n(a.solar_battery),
				grid: n(a.grid_battery)
			}),
			this.tr("sets.days_week_delivered", { kwh: n(a.delivered) }),
			a.cycles === null ? null : this.tr("sets.days_week_cycles", { n: this.num(a.cycles, 1) }),
			a.efficiency === null ? null : this.tr("sets.days_week_efficiency", { pct: z(a.efficiency * 100, this.locale) }) + (a.efficiency_days && a.efficiency_days < 7 ? ` (${this.tr("sets.days_n", { n: a.efficiency_days })})` : ""),
			a.grid_price === null ? null : this.tr("sets.days_week_price", { price: F(a.grid_price, this.locale) })
		].filter((e) => e !== null);
		return C`<section class="card" aria-label=${this.tr("sets.days_title")}>
      <div class="head">
        <h2>${this.tr("sets.days_title")}</h2>
        <div class="legend">
          <span
            ><i style="background:var(--z-solar)"></i
            >${this.tr("sets.days_solar")}</span
          >
          <span
            ><i style="background:var(--z-charge)"></i
            >${this.tr("sets.days_grid")}</span
          >
          <span
            ><i style="background:var(--z-deliver)"></i
            >${this.tr("sets.days_house")}</span
          >
          <span
            ><i style="background:var(--z-export)"></i
            >${this.tr("sets.days_export")}</span
          >
        </div>
      </div>
      <span class="muted">${this.tr("sets.days_note")}</span>
      <div class="table" role="table">
        <div class="tr" role="row">
          <span role="columnheader"></span>
          ${e.days.map((e) => C`<span role="columnheader" class="dh ${e.date === r ? "today" : ""}">${s(e.date)}</span>`)}
        </div>
        <div class="tr bars" aria-hidden="true">
          <span class="rh axis"
            ><small>${this.tr("sets.days_up")}</small
            ><small>${this.tr("sets.days_down")}</small></span
          >
          ${t.map((t, n) => C`<div class="daybar" style="--half:${80}px">
                <div class="up">
                  <i style="height:${t.solar}px;background:var(--z-solar)"></i
                  ><i style="height:${t.grid}px;background:var(--z-charge)"></i>
                </div>
                <div class="dn">
                  <i style="height:${t.house}px;background:var(--z-deliver)"></i
                  ><i
                    style="height:${t.export}px;background:var(--z-export)"
                  ></i>
                </div>
                <span class="sr">${s(e.days[n].date)}</span>
              </div>`)}
        </div>
        ${i(this.tr("sets.days_charged"), this.tr("sets.days_charged_sub"), (e) => n(e.solar_battery + e.grid_battery))}
        ${i(this.tr("sets.days_delivered"), this.tr("sets.days_delivered_sub"), (e) => n(e.battery_house + e.battery_grid))}
        ${i(this.tr("sets.days_cycles"), null, (e) => e.cycles === null ? "–" : this.num(e.cycles, 2))}
        ${i(this.tr("sets.days_soc"), this.tr("sets.days_soc_sub"), (e) => e.soc_min === null || e.soc_max === null ? "–" : `${this.num(e.soc_min)}–${z(e.soc_max, this.locale)}`)}
      </div>
      <div class="week">
        <span class="rh"
          >${this.tr("sets.days_week")}<small
            >${o && r ? `${s(o)} – ${s(r)}` : ""}</small
          ></span
        >
        <span>${c.join(" · ")}</span>
      </div>
      <p class="text small">
        ${this.tr("sets.days_explain", { usable: e.usable_kwh === null ? "–" : n(e.usable_kwh) })}
      </p>
    </section>`;
	}
	renderActivity(e) {
		let t = new Date(e.now).getTime(), n = t - 864e5, r = (e) => Math.max(0, Math.min(100, (new Date(e).getTime() - n) / (t - n) * 100)), i = {
			charge: 0,
			deliver: 0
		};
		return C`<section
      class="card"
      aria-label=${this.tr("sets.activity_title")}
    >
      <div class="head">
        <h2>${this.tr("sets.activity_title")}</h2>
        <div class="legend">
          <span
            ><i style="background:${K("charge")}"></i
            >${this.tr("action.charge")}</span
          >
          <span
            ><i style="background:${K("deliver")}"></i
            >${this.tr("action.deliver")}</span
          >
          <span
            ><i style="background:${K("hold")}"></i
            >${this.tr("action.hold")}</span
          >
        </div>
      </div>
      <div class="activity" aria-hidden="true">
        ${e.activity_24h.map((e) => {
			e.action in i && (i[e.action] += 1);
			let t = r(e.start);
			return C`<div
            title="${B(e.start, this.locale, this.timeZone)}–${B(e.end, this.locale, this.timeZone)} · ${this.tr(`action.${e.action}`)}"
            style="left:${t}%;width:${r(e.end) - t}%;background:${K(e.action)}"
          ></div>`;
		})}
      </div>
      <div class="hours">
        ${[
			0,
			4,
			8,
			12,
			16,
			20
		].map((e) => C`<span>${B(new Date(n + e * 36e5).toISOString(), this.locale, this.timeZone)}</span>`)}
        <span>${this.tr("plan.now_short")}</span>
      </div>
      ${e.activity_24h.length ? T : C`<p class="text small">${this.tr("sets.no_activity")}</p>`}
    </section>`;
	}
	static {
		this.styles = o`
    :host {
      display: flex;
      flex-direction: column;
      gap: 20px;
      color: var(--z-text);
      font-family: var(--z-font);
    }
    .card {
      background: var(--z-card);
      border: 1px solid var(--z-border);
      border-radius: 16px;
      padding: 20px 24px;
      display: flex;
      flex-direction: column;
      gap: 14px;
      min-width: 0;
    }
    .skeleton {
      min-height: 300px;
    }
    h2 {
      margin: 0;
      font-family: var(--z-font-head);
      font-size: 20px;
    }
    .head {
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      justify-content: space-between;
      gap: 8px 12px;
    }
    .muted {
      font-size: 13px;
      color: var(--z-muted);
    }
    .text {
      margin: 0;
      font-size: 14px;
      line-height: 1.5;
      color: var(--z-muted);
    }
    .text.small {
      font-size: 13px;
    }
    .summary {
      flex-direction: row;
      flex-wrap: wrap;
      align-items: center;
      gap: 16px 32px;
    }
    .stat {
      display: flex;
      flex-direction: column;
      gap: 2px;
    }
    .cap {
      font-size: 12px;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--z-muted);
    }
    .value {
      font-family: var(--z-font-head);
      font-size: 24px;
      font-weight: 700;
      font-variant-numeric: tabular-nums;
    }
    .nm {
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .pen {
      display: inline-grid;
      place-items: center;
      width: 28px;
      height: 28px;
      padding: 0;
      border: 1px solid var(--z-border);
      border-radius: 8px;
      background: none;
      color: var(--z-muted);
      font: inherit;
      font-size: 14px;
      cursor: pointer;
    }
    .idl {
      display: inline-flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 4px;
    }
    .ph {
      display: inline-block;
      padding: 1px 8px;
      border-radius: 999px;
      font-size: 11.5px;
      font-weight: 600;
    }
    .ph.L1 {
      background: color-mix(in srgb, #f2a900 22%, transparent);
      color: var(--z-text);
    }
    .ph.L2 {
      background: color-mix(in srgb, #3d7be6 26%, transparent);
      color: var(--z-text);
    }
    .ph.L3 {
      background: color-mix(in srgb, #16917a 28%, transparent);
      color: var(--z-text);
    }
    .ph.unk {
      background: var(--z-track);
      color: var(--z-muted);
    }
    .pg {
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }
    .card.phases {
      flex-direction: row;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px 16px;
      padding: 12px 16px;
      font-size: 13px;
    }
    .total .fuse {
      flex-basis: 100%;
      color: var(--z-warn-text);
      font-size: 12.5px;
    }
    .limits {
      display: flex;
      flex-direction: column;
      gap: 4px;
      font-size: 13.5px;
    }
    .lim {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
    }
    .lim .muted {
      font-size: 12px;
    }
    .lim.zero {
      color: var(--z-warn-text);
    }
    .warnl {
      display: block;
      margin-top: 4px;
      padding: 4px 10px;
      border-radius: 8px;
      background: var(--z-warn-bg, #fdf0dc);
      color: var(--z-warn-text, #7a4a06);
      font-size: 12.5px;
    }
    .limits .more {
      margin: 0;
      padding: 8px 12px;
      border-radius: 10px;
      background: var(--z-info-bg);
      font-size: 12.5px;
    }
    .small {
      font-size: 12px;
    }
    .info {
      width: 20px;
      height: 20px;
      border-radius: 50%;
      border: 1px solid var(--z-accent, #4a8cff);
      background: none;
      color: var(--z-accent, #4a8cff);
      font: italic 600 11px/1 serif;
      cursor: pointer;
      padding: 0;
    }
    .info.on {
      background: var(--z-accent, #4a8cff);
      color: #fff;
    }
    .phases .warn {
      flex-basis: 100%;
      color: var(--z-warn-text);
      font-size: 12.5px;
    }
    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(min(100%, 380px), 1fr));
      gap: 12px;
    }
    .card.compact {
      gap: 0;
      padding: 12px 16px;
      cursor: pointer;
    }
    .compact h3 {
      margin: 0;
      font-family: var(--z-font-head);
      font-size: 17px;
    }
    .compact.open {
      border-color: var(--z-charge);
    }
    .compact.off {
      opacity: 0.55;
    }
    .crow {
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      gap: 4px 14px;
      margin-top: 8px;
    }
    .asked {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      font-size: 13px;
      color: var(--z-muted);
    }
    dd .asked {
      font-size: inherit;
      color: var(--z-text);
    }
    .dot {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: var(--z-track);
      border: 1px solid var(--z-muted);
      box-sizing: border-box;
    }
    .dot.on {
      background: var(--z-soc-good, #5fb37f);
      border-color: transparent;
    }
    .cstart {
      margin: 6px 0 0;
      font-size: 12px;
    }
    .distnote {
      margin: 8px 0 0;
      font-size: 13px;
      color: var(--z-temp-warm, #e8954a);
    }
    .csoc {
      font-family: var(--z-font-head);
      font-size: 24px;
      font-weight: 700;
    }
    .cmeta {
      margin-left: auto;
    }
    .bar.thin {
      height: 6px;
      margin-top: 8px;
    }
    .row {
      display: flex;
      flex-wrap: wrap;
      gap: 16px;
      align-items: stretch;
    }
    .set {
      flex: 1 1 340px;
      max-width: 460px;
    }
    .packs {
      flex: 999 1 520px;
    }
    .chip {
      padding: 6px 12px;
      border-radius: 999px;
      font-size: 13px;
      font-weight: 600;
      white-space: nowrap;
      background: var(--z-track);
    }
    .chip.charging {
      background: var(--z-charge);
      color: #fff;
    }
    .chip.discharging {
      background: var(--z-warn-bg);
      color: var(--z-warn-text);
    }
    .chip.offline,
    .heads {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      flex-wrap: wrap;
      justify-content: flex-end;
    }
    .pref {
      font-size: 11.5px;
      padding: 2px 8px;
      border-radius: 999px;
      border: 1px solid var(--z-border);
      color: var(--z-muted);
      white-space: nowrap;
    }
    .pref.on {
      border-color: var(--z-accent, var(--z-charge));
      color: var(--z-accent, var(--z-charge));
      font-weight: 600;
    }
    .chip.calibrating {
      background: var(--z-warn-bg);
      color: var(--z-warn-text);
    }
    .cal {
      margin: 12px 0 4px;
      padding: 10px 12px;
      border-radius: 10px;
      background: var(--z-warn-bg);
      color: var(--z-warn-text);
    }
    .cal .muted {
      color: inherit;
      opacity: 0.85;
    }
    .cal-title {
      font-weight: 600;
    }
    .cal-bar {
      height: 6px;
      border-radius: 3px;
      background: color-mix(in srgb, var(--z-warn-text) 22%, transparent);
      margin: 8px 0 4px;
      overflow: hidden;
    }
    .cal-bar > div {
      height: 100%;
      background: var(--z-warn-text);
    }
    .cal-ends {
      display: flex;
      justify-content: space-between;
      font-size: 11.5px;
    }
    .cal p {
      margin: 6px 0 0;
      font-size: 12.5px;
    }
    p.cal.small {
      margin: 6px 0 0;
      padding: 4px 8px;
      font-size: 12px;
    }
    .calpacks {
      margin: 0 0 10px;
      font-size: 12.5px;
    }
    .chip.fault {
      background: var(--z-warn-bg);
      color: var(--z-warn-text);
    }
    .big-row {
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      gap: 4px 10px;
    }
    .big {
      font-family: var(--z-font-head);
      font-size: 34px;
      font-weight: 700;
    }
    .mid {
      font-family: var(--z-font-head);
      font-size: 26px;
      font-weight: 700;
    }
    .bar {
      position: relative;
      height: 12px;
      background: var(--z-track);
      border-radius: 6px;
      overflow: hidden;
    }
    .bar.thin {
      height: 8px;
    }
    :host {
      --z-soc-low: #e06c6c;
      --z-soc-mid: #e3c45a;
      --z-soc-good: #5fb37f;
      --z-temp-cold: #5aa9e6;
      --z-temp-warm: #e8954a;
    }
    .fill {
      height: 100%;
      background: var(--z-text);
      border-radius: 6px;
    }
    .t-low,
    .t-hot {
      color: var(--z-soc-low);
    }
    .t-mid {
      color: var(--z-soc-mid);
    }
    .t-good,
    .t-normal {
      color: var(--z-soc-good);
    }
    .t-cold {
      color: var(--z-temp-cold);
    }
    .t-warm {
      color: var(--z-temp-warm);
    }
    .mark {
      position: absolute;
      top: 0;
      bottom: 0;
      border-left: 2px solid var(--z-card);
    }
    dl {
      margin: 0;
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 10px 16px;
    }
    dt {
      font-size: 12px;
      color: var(--z-muted);
    }
    dd {
      margin: 0;
      font-weight: 600;
      font-variant-numeric: tabular-nums;
    }
    .og {
      margin-top: 14px;
      padding-top: 12px;
      border-top: 1px solid var(--z-border);
    }
    .og-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
    }
    .og-title {
      font-weight: 600;
    }
    .og-sub {
      font-size: 13px;
    }
    .og-note {
      margin: 8px 0 0;
      font-size: 13px;
    }
    .og-warn {
      padding: 8px 10px;
      border-radius: 8px;
      background: var(--z-warn-bg);
      color: var(--z-warn-text);
    }
    .seg {
      display: inline-flex;
      padding: 3px;
      border-radius: 999px;
      background: var(--z-track);
    }
    .seg button {
      min-height: 30px;
      padding: 0 14px;
      border: 0;
      border-radius: 999px;
      background: none;
      color: var(--z-text);
      font: inherit;
      cursor: pointer;
    }
    .seg button.on {
      background: var(--z-text);
      color: var(--z-on-text);
      font-weight: 600;
    }
    .seg button:disabled {
      cursor: default;
      opacity: 0.6;
    }
    .sf {
      margin-top: 14px;
      padding: 10px 12px;
      border-radius: 10px;
      background: var(--z-warn-bg);
      color: var(--z-warn-text);
      font-size: 13px;
      display: grid;
      gap: 3px;
    }
    .sf .muted {
      color: inherit;
      opacity: 0.8;
    }
    .sf-title {
      font-weight: 600;
      font-size: 14px;
    }
    .sf-past {
      margin: 12px 0 0;
      font-size: 13px;
    }
    .foot {
      margin-top: auto;
      padding-top: 12px;
      border-top: 1px solid var(--z-border);
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      font-size: 13px;
      color: var(--z-muted);
    }
    .button {
      min-height: 44px;
      display: inline-flex;
      align-items: center;
      padding: 0 16px;
      border-radius: 999px;
      border: 1px solid var(--z-border);
      text-decoration: none;
      font-size: 14px;
      color: var(--z-text);
    }
    .button:focus-visible {
      outline: 2px solid var(--z-charge);
      outline-offset: 2px;
    }
    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
      gap: 12px;
    }
    .pack {
      border: 1px solid var(--z-border);
      border-radius: 12px;
      padding: 14px 16px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .pack.off {
      opacity: 0.6;
    }
    .ph {
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 8px;
    }
    .pack dl {
      font-size: 14px;
      gap: 8px 12px;
    }
    .delta {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
    }
    .tag {
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 11px;
      font-weight: 600;
    }
    .tag.good,
    .cell.good {
      background: var(--z-good-bg);
      color: var(--z-good-text);
    }
    .tag.balancing,
    .cell.balancing {
      background: var(--z-warn-bg);
      color: var(--z-warn-text);
    }
    .tag.imbalance,
    .cell.imbalance {
      background: var(--z-bad-bg);
      color: var(--z-bad-text);
    }
    .tag.none {
      background: var(--z-track);
      color: var(--z-muted);
    }
    .table {
      display: flex;
      flex-direction: column;
      gap: 6px;
      overflow-x: auto;
    }
    .tr {
      display: grid;
      grid-template-columns: 130px repeat(7, minmax(52px, 1fr));
      gap: 6px;
      align-items: center;
    }
    .dh {
      text-align: center;
      font-size: 12px;
      color: var(--z-muted);
    }
    .rh {
      font-size: 14px;
      font-weight: 600;
    }
    .cell {
      min-height: 36px;
      display: flex;
      align-items: center;
      justify-content: center;
      border-radius: 8px;
      font-size: 13px;
      font-weight: 600;
      font-variant-numeric: tabular-nums;
    }
    .cell.val {
      background: var(--z-track);
      font-weight: 400;
      font-size: 14px;
    }
    .cell.val.empty {
      color: var(--z-muted);
    }
    .cell.val {
      white-space: nowrap;
    }
    .dh.today {
      color: var(--z-text);
      font-weight: 600;
    }
    .rh small {
      display: block;
      font-size: 12px;
      font-weight: 400;
      color: var(--z-muted);
    }
    .rh.axis {
      align-self: stretch;
      display: flex;
      flex-direction: column;
      justify-content: space-around;
    }
    .daybar {
      position: relative;
      height: calc(var(--half) * 2 + 8px);
      border-top: 0;
      background: linear-gradient(var(--z-border), var(--z-border)) 0
        calc(var(--half) + 4px) / 100% 1px no-repeat;
    }
    .daybar .up,
    .daybar .dn {
      position: absolute;
      left: 25%;
      right: 25%;
      display: flex;
    }
    .daybar .up {
      bottom: calc(var(--half) + 4px);
      flex-direction: column-reverse;
    }
    .daybar .dn {
      top: calc(var(--half) + 5px);
      flex-direction: column;
    }
    .daybar i {
      display: block;
    }
    .daybar .up i:last-child {
      border-radius: 4px 4px 0 0;
    }
    .daybar .dn i:last-child {
      border-radius: 0 0 4px 4px;
    }
    .sr {
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip: rect(0 0 0 0);
    }
    .week {
      display: grid;
      grid-template-columns: 130px 1fr;
      gap: 6px;
      align-items: center;
      border-top: 1px solid var(--z-border);
      padding-top: 12px;
      font-size: 14px;
    }
    @media (max-width: 600px) {
      .tr {
        grid-template-columns: 84px repeat(7, minmax(64px, 1fr));
      }
      .week {
        grid-template-columns: 1fr;
      }
    }
    .legend {
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      font-size: 13px;
      color: var(--z-muted);
    }
    .legend span {
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }
    .legend i {
      width: 14px;
      height: 14px;
      border-radius: 3px;
      display: inline-block;
    }
    .activity {
      position: relative;
      height: 22px;
      border-radius: 6px;
      overflow: hidden;
      background: var(--z-track);
    }
    .activity div {
      position: absolute;
      top: 0;
      bottom: 0;
    }
    .hours {
      display: flex;
      justify-content: space-between;
      font-size: 11px;
      color: var(--z-muted);
      font-variant-numeric: tabular-nums;
    }
    @media (max-width: 700px) {
      .card {
        padding: 16px;
      }
      .set {
        max-width: none;
      }
    }
  `;
	}
};
q([A({ attribute: !1 })], X.prototype, "days", void 0), q([A({ attribute: !1 })], X.prototype, "view", void 0), q([A({ attribute: !1 })], X.prototype, "fuseGroups", void 0), q([A({ attribute: !1 })], X.prototype, "uiLang", void 0), q([A()], X.prototype, "locale", void 0), q([A()], X.prototype, "timeZone", void 0), q([A({ type: Boolean })], X.prototype, "admin", void 0), q([A({ attribute: !1 })], X.prototype, "save", void 0), q([A({ attribute: !1 })], X.prototype, "setOffgrid", void 0), q([A({ attribute: !1 })], X.prototype, "reload", void 0), q([j()], X.prototype, "openSet", void 0), q([j()], X.prototype, "limitTip", void 0), q([j()], X.prototype, "editing", void 0), X = q([M("zephyr-sets")], X);
// src/cards.ts
var It = 6e4, Lt = 1e4, Z = class extends k {
	constructor(...e) {
		super(...e), this.error = null, this.loadedOnce = !1;
	}
	get uiLang() {
		return Ve(this.hass?.locale?.language ?? this.hass?.language);
	}
	get locale() {
		return this.hass?.locale?.language ?? this.hass?.language ?? "en";
	}
	get timeZone() {
		return this.hass?.config.time_zone ?? Intl.DateTimeFormat().resolvedOptions().timeZone;
	}
	tr(e, t = {}) {
		return N(this.uiLang, e, t);
	}
	connectedCallback() {
		super.connectedCallback(), this.timer = window.setInterval(() => void this.safeLoad(), this.every), this.hass && this.safeLoad();
	}
	disconnectedCallback() {
		super.disconnectedCallback(), window.clearInterval(this.timer);
	}
	updated() {
		this.toggleAttribute("dark", !!this.hass?.themes?.darkMode), this.hass && !this.loadedOnce && (this.loadedOnce = !0, this.safeLoad());
	}
	async safeLoad() {
		if (this.hass && !document.hidden) try {
			await this.load(), this.error = null;
		} catch {
			this.error = this.tr("card.not_loaded");
		}
	}
	static {
		this.styles = [gt, o`
      :host {
        display: block;
        container-type: inline-size;
      }
      ha-card {
        display: block;
        padding: 16px 18px;
        color: var(--z-text);
        font-family: var(--z-font);
        background: var(
          --ha-card-background,
          var(--card-background-color, var(--z-card))
        );
      }
      h2 {
        margin: 0;
        font-family: var(--z-font-head);
        font-size: 18px;
      }
      .muted {
        color: var(--z-muted);
      }
      .err {
        margin: 0;
        font-size: 13px;
        color: var(--z-muted);
      }
    `];
	}
};
q([A({ attribute: !1 })], Z.prototype, "hass", void 0), q([j()], Z.prototype, "error", void 0);
var Q = class extends Z {
	constructor(...e) {
		super(...e), this.config = { type: "" };
	}
	get every() {
		return It;
	}
	async load() {
		this.view = await this.hass.callWS({ type: "zephyr/plan" });
	}
	render() {
		let e = this.config, t = Math.min(480, Math.max(60, Number(e.height) || 96));
		return C`<ha-card>
      ${this.error && !this.view ? C`<p class="err">${this.error}</p>` : T}
      <zephyr-prices-plan
        embedded
        style=${`--z-plot-h:${t}px`}
        .view=${this.view}
        .uiLang=${this.uiLang}
        .locale=${this.locale}
        .timeZone=${this.timeZone}
        .period=${this.period ?? e.period ?? "today"}
        .opts=${{
			title: e.title,
			lane: e.lane,
			buttons: e.buttons
		}}
        @zephyr-period=${(e) => {
			e.stopPropagation(), this.period = e.detail;
		}}
      ></zephyr-prices-plan>
    </ha-card>`;
	}
};
q([A({ attribute: !1 })], Q.prototype, "config", void 0), q([j()], Q.prototype, "view", void 0), q([j()], Q.prototype, "period", void 0), Q = q([M("zephyr-prices-card-body")], Q);
function Rt(e, t) {
	if (e === null || Math.abs(e) < 5 || t <= 0) return {
		left: 50,
		width: 0,
		dir: null
	};
	let n = Math.min(50, Math.abs(e) / t * 50);
	return e < 0 ? {
		left: 50,
		width: n,
		dir: "deliver"
	} : {
		left: 50 - n,
		width: n,
		dir: "charge"
	};
}
function zt(e) {
	let t = e.filter((e) => e.soc != null && (e.capacity_kwh ?? 0) > 0), n = t.reduce((e, t) => e + t.capacity_kwh, 0);
	return {
		total: e.reduce((e, t) => e + (t.power_w ?? 0), 0),
		cap: e.reduce((e, t) => e + (t.capacity_kwh ?? 0), 0),
		packs: e.reduce((e, t) => e + t.packs.length, 0),
		soc: n ? t.reduce((e, t) => e + t.soc * t.capacity_kwh, 0) / n : null,
		cycles: e.map((e) => e.cycles).filter((e) => e != null)
	};
}
function Bt(e) {
	return Array.from({ length: e }, (e, t) => t + 1);
}
function Vt(e) {
	let t = e.power_limits, n = t?.charge?.model ?? t?.charge?.reported ?? null, r = t?.deliver?.model ?? t?.deliver?.reported ?? null;
	return Math.max(n ?? 0, r ?? 0) || 800;
}
var $ = class extends Z {
	constructor(...e) {
		super(...e), this.config = { type: "" };
	}
	get every() {
		return Lt;
	}
	async load() {
		this.view = await this.hass.callWS({ type: "zephyr/sets" });
	}
	w(e) {
		return `${new Intl.NumberFormat(this.locale, { maximumFractionDigits: 0 }).format(Math.abs(Math.round(e)))} W`;
	}
	n(e, t = 1) {
		return new Intl.NumberFormat(this.locale, {
			minimumFractionDigits: t,
			maximumFractionDigits: t
		}).format(e);
	}
	openPanel() {
		history.pushState(null, "", "/zephyr"), window.dispatchEvent(new CustomEvent("location-changed"));
	}
	render() {
		let e = this.view;
		if (!e) return C`<ha-card class="compact"
        >${this.error ? C`<p class="err">${this.error}</p>` : C`<div class="skel"></div>`}</ha-card
      >`;
		let t = e.sets, n = wt(e), r = (e) => n[e.number] ?? this.tr("sets.set", { n: e.number }), { total: i, cap: a, packs: o, soc: s, cycles: c } = zt(t);
		return this.renderCompact(t, r, i, s, a, o, c, (e) => e === null || Math.abs(e) < 5 ? "idle" : e < 0 ? "del" : "chg");
	}
	renderCompact(e, t, n, r, i, a, o, s) {
		let c = this.config, l = e.map((e) => e.enclosure_temp).filter((e) => e != null), u = [o.length ? this.tr("card.cycles_n", { n: this.n(o.reduce((e, t) => e + t, 0)) }) : "", l.length ? `${Math.round(Math.max(...l))} °C` : ""].filter(Boolean).join(" · "), d = (e) => Math.abs(e) >= 5 ? this.tr(e < 0 ? "card.delivering" : "card.charging") : this.tr("card.idle"), f = (e) => e < 20 ? "var(--z-soc-low,#e06c6c)" : e < 50 ? "var(--z-soc-mid,#e3c45a)" : "var(--z-soc-good,#5fb37f)";
		return C`<ha-card class="compact">
      <div class="crow">
        <b class="ctitle">${c.title ?? this.tr("card.sets_title")}</b>
        <span class="muted small"
          >${r === null ? T : C`SoC <b class="csoc">${this.n(r, 0)} %</b> · `}<b
            class=${s(n)}
            >${this.w(n)}</b
          >
          ${d(n)}</span
        >
      </div>
      <div class="crow muted small">
        <span
          >${this.tr(e.length === 1 ? "card.sets_sub_1" : "card.sets_sub", {
			sets: e.length,
			packs: a,
			kwh: this.n(i)
		})}</span
        >
        <span>${u}</span>
      </div>
      ${e.map((e) => {
			let n = Rt(e.power_w, Vt(e)), r = s(e.power_w);
			return C`<button
          type="button"
          class="cset"
          @click=${() => this.openPanel()}
        >
          <span class="cname"
            >${t(e)}
            <span class="muted small"
              >·
              ${e.online ? this.tr(`card.state_${r}`).toLowerCase() : this.tr("card.offline")}</span
            ></span
          >
          <span class="cpw ${r}"
            >${e.power_w === null ? "–" : this.w(e.power_w)}</span
          >
          <span class="pbar thin" aria-hidden="true">
            <span class="mid"></span>
            ${n.dir ? C`<span class="f ${n.dir}" style=${`left:${n.left}%;width:${n.width}%`}></span>` : T}
          </span>
          ${c.packs !== !1 && e.packs.length ? C`<span class="chips">
                  ${e.packs.map((t, n) => C`<span class="chip"
                        ><i style=${`background:${f(t.soc)}`}></i
                        >${this.tr("card.pack", { n: Bt(e.packs.length)[n] })}
                        <b>${Math.round(t.soc)} %</b></span
                      >`)}
                </span>` : T}
        </button>`;
		})}
    </ha-card>`;
	}
	static {
		this.styles = [...Z.styles, o`
      ha-card.compact {
        padding: 12px 14px;
      }
      .crow {
        display: flex;
        justify-content: space-between;
        align-items: baseline;
        gap: 4px 12px;
        flex-wrap: wrap;
      }
      .ctitle {
        font-size: 14px;
      }
      .csoc {
        font-family: var(--z-font-head);
        font-size: 16px;
        color: var(--z-text);
      }
      .cset {
        all: unset;
        cursor: pointer;
        display: grid;
        grid-template-columns: 1fr auto;
        gap: 4px 10px;
        align-items: center;
        padding: 8px 0 2px;
        margin-top: 6px;
        border-top: 1px solid var(--z-border);
        width: 100%;
      }
      .cset:focus-visible {
        outline: 2px solid var(--z-charge);
      }
      .cname {
        font-weight: 600;
        min-width: 0;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
      .cname .muted {
        font-weight: 400;
      }
      .cpw {
        font-family: var(--z-font-head);
        font-size: 16px;
        font-weight: 700;
        font-variant-numeric: tabular-nums;
      }
      .pbar.thin {
        grid-column: 1 / -1;
        display: block;
        height: 5px;
        margin: 0;
      }
      .chips {
        grid-column: 1 / -1;
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        margin-top: 2px;
      }
      .chip {
        display: inline-flex;
        align-items: center;
        gap: 5px;
        font-size: 12px;
        padding: 3px 8px;
        border-radius: 999px;
        background: var(--z-track);
      }
      .chip i {
        width: 8px;
        height: 8px;
        border-radius: 2px;
      }
      .small {
        font-size: 13px;
      }
      .del {
        color: var(--z-deliver);
      }
      .chg {
        color: var(--z-charge);
      }
      .idle {
        color: var(--z-muted);
      }
      .pbar {
        position: relative;
        background: var(--z-track);
        border-radius: 999px;
      }
      .pbar .mid {
        position: absolute;
        left: 50%;
        top: -2px;
        bottom: -2px;
        width: 2px;
        background: var(--z-muted);
        opacity: 0.6;
      }
      .pbar .f {
        position: absolute;
        top: 0;
        bottom: 0;
        border-radius: 999px;
      }
      .pbar .f.deliver {
        background: var(--z-deliver);
      }
      .pbar .f.charge {
        background: var(--z-charge);
      }
      .skel {
        height: 180px;
        border-radius: 12px;
        background: var(--z-track);
      }
    `];
	}
};
q([A({ attribute: !1 })], $.prototype, "config", void 0), q([j()], $.prototype, "view", void 0), $ = q([M("zephyr-sets-card-body")], $);
var Ht = class extends k {
	get uiLang() {
		return Ve(this.hass?.locale?.language ?? this.hass?.language);
	}
	render() {
		return !this.hass || !this.config ? C`` : C`<ha-form
      .hass=${this.hass}
      .data=${this.config}
      .schema=${this.schema()}
      .computeLabel=${(e) => this.label(e.name)}
      @value-changed=${(e) => this.dispatchEvent(new CustomEvent("config-changed", {
			detail: { config: e.detail.value },
			bubbles: !0,
			composed: !0
		}))}
    ></ha-form>`;
	}
};
q([A({ attribute: !1 })], Ht.prototype, "hass", void 0), q([A({ attribute: !1 })], Ht.prototype, "config", void 0);
var Ut = class extends Ht {
	schema() {
		let e = (e) => N(this.uiLang, e);
		return [
			{
				name: "title",
				selector: { text: {} }
			},
			{
				name: "period",
				selector: { select: {
					mode: "dropdown",
					options: [
						{
							value: "today",
							label: e("plan.today")
						},
						{
							value: "tomorrow",
							label: e("plan.tomorrow")
						},
						{
							value: "both",
							label: e("plan.both")
						}
					]
				} }
			},
			{
				name: "buttons",
				selector: { boolean: {} }
			},
			{
				name: "lane",
				selector: { boolean: {} }
			},
			{
				name: "height",
				selector: { number: {
					min: 60,
					max: 480,
					step: 10,
					unit_of_measurement: "px"
				} }
			}
		];
	}
	label(e) {
		return N(this.uiLang, `card.opt.${e}`);
	}
};
Ut = q([M("zephyr-prices-card-editor-body")], Ut);
var Wt = class extends Ht {
	schema() {
		return [{
			name: "title",
			selector: { text: {} }
		}, {
			name: "packs",
			selector: { boolean: {} }
		}];
	}
	label(e) {
		return N(this.uiLang, `card.opt.${e}`);
	}
};
Wt = q([M("zephyr-sets-card-editor-body")], Wt);
export { Q as ZephyrPricesCardBody, Ut as ZephyrPricesCardEditorBody, $ as ZephyrSetsCardBody, Wt as ZephyrSetsCardEditorBody, Bt as packNumbers, Rt as powerBar, zt as setsSummary };
