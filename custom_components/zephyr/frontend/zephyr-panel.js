var e = 1e4;
function t(t, n) {
	let r = t ?? n;
	return n - r < 6e4 ? {
		status: "reloading",
		retryMs: 2e3,
		since: r
	} : {
		status: "not_loaded",
		retryMs: e,
		since: r
	};
}
function n(e, n) {
	if (n.type === "unloaded") return {
		state: {
			status: "reloading",
			since: n.at
		},
		retryMs: 3e3
	};
	if (n.type === "not_loaded") {
		let r = t(e.since, n.at);
		return {
			state: {
				status: r.status,
				since: r.since
			},
			retryMs: r.retryMs
		};
	}
	return {
		state: {
			status: "ok",
			since: null
		},
		refresh: e.status === "reloading"
	};
}
// src/define.ts
function r(e) {
	return (t) => (customElements.get(e) || customElements.define(e, t), t);
}
// node_modules/@lit/reactive-element/css-tag.js
var i = globalThis, a = i.ShadowRoot && (i.ShadyCSS === void 0 || i.ShadyCSS.nativeShadow) && "adoptedStyleSheets" in Document.prototype && "replace" in CSSStyleSheet.prototype, o = Symbol(), s = /* @__PURE__ */ new WeakMap(), c = class {
	constructor(e, t, n) {
		if (this._$cssResult$ = !0, n !== o) throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");
		this.cssText = e, this.t = t;
	}
	get styleSheet() {
		let e = this.o, t = this.t;
		if (a && e === void 0) {
			let n = t !== void 0 && t.length === 1;
			n && (e = s.get(t)), e === void 0 && ((this.o = e = new CSSStyleSheet()).replaceSync(this.cssText), n && s.set(t, e));
		}
		return e;
	}
	toString() {
		return this.cssText;
	}
}, l = (e) => new c(typeof e == "string" ? e : e + "", void 0, o), u = (e, ...t) => new c(e.length === 1 ? e[0] : t.reduce((t, n, r) => t + ((e) => {
	if (!0 === e._$cssResult$) return e.cssText;
	if (typeof e == "number") return e;
	throw Error("Value passed to 'css' function must be a 'css' function result: " + e + ". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.");
})(n) + e[r + 1], e[0]), e, o), d = (e, t) => {
	if (a) e.adoptedStyleSheets = t.map((e) => e instanceof CSSStyleSheet ? e : e.styleSheet);
	else for (let n of t) {
		let t = document.createElement("style"), r = i.litNonce;
		r !== void 0 && t.setAttribute("nonce", r), t.textContent = n.cssText, e.appendChild(t);
	}
}, f = a ? (e) => e : (e) => e instanceof CSSStyleSheet ? ((e) => {
	let t = "";
	for (let n of e.cssRules) t += n.cssText;
	return l(t);
})(e) : e, { is: p, defineProperty: m, getOwnPropertyDescriptor: h, getOwnPropertyNames: g, getOwnPropertySymbols: ee, getPrototypeOf: te } = Object, _ = globalThis, ne = _.trustedTypes, re = ne ? ne.emptyScript : "", ie = _.reactiveElementPolyfillSupport, ae = (e, t) => e, oe = {
	toAttribute(e, t) {
		switch (t) {
			case Boolean:
				e = e ? re : null;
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
}, se = (e, t) => !p(e, t), ce = {
	attribute: !0,
	type: String,
	converter: oe,
	reflect: !1,
	useDefault: !1,
	hasChanged: se
};
Symbol.metadata ??= Symbol("metadata"), _.litPropertyMetadata ??= /* @__PURE__ */ new WeakMap();
var le = class extends HTMLElement {
	static addInitializer(e) {
		this._$Ei(), (this.l ??= []).push(e);
	}
	static get observedAttributes() {
		return this.finalize(), this._$Eh && [...this._$Eh.keys()];
	}
	static createProperty(e, t = ce) {
		if (t.state && (t.attribute = !1), this._$Ei(), this.prototype.hasOwnProperty(e) && ((t = Object.create(t)).wrapped = !0), this.elementProperties.set(e, t), !t.noAccessor) {
			let n = Symbol(), r = this.getPropertyDescriptor(e, n, t);
			r !== void 0 && m(this.prototype, e, r);
		}
	}
	static getPropertyDescriptor(e, t, n) {
		let { get: r, set: i } = h(this.prototype, e) ?? {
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
		return this.elementProperties.get(e) ?? ce;
	}
	static _$Ei() {
		if (this.hasOwnProperty(ae("elementProperties"))) return;
		let e = te(this);
		e.finalize(), e.l !== void 0 && (this.l = [...e.l]), this.elementProperties = new Map(e.elementProperties);
	}
	static finalize() {
		if (this.hasOwnProperty(ae("finalized"))) return;
		if (this.finalized = !0, this._$Ei(), this.hasOwnProperty(ae("properties"))) {
			let e = this.properties, t = [...g(e), ...ee(e)];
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
			for (let e of n) t.unshift(f(e));
		} else e !== void 0 && t.push(f(e));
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
		return d(e, this.constructor.elementStyles), e;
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
			let i = (n.converter?.toAttribute === void 0 ? oe : n.converter).toAttribute(t, n.type);
			this._$Em = e, i == null ? this.removeAttribute(r) : this.setAttribute(r, i), this._$Em = null;
		}
	}
	_$AK(e, t) {
		let n = this.constructor, r = n._$Eh.get(e);
		if (r !== void 0 && this._$Em !== r) {
			let e = n.getPropertyOptions(r), i = typeof e.converter == "function" ? { fromAttribute: e.converter } : e.converter?.fromAttribute === void 0 ? oe : e.converter;
			this._$Em = r;
			let a = i.fromAttribute(t, e.type);
			this[r] = a ?? this._$Ej?.get(r) ?? a, this._$Em = null;
		}
	}
	requestUpdate(e, t, n, r = !1, i) {
		if (e !== void 0) {
			let a = this.constructor;
			if (!1 === r && (i = this[e]), n ??= a.getPropertyOptions(e), !((n.hasChanged ?? se)(i, t) || n.useDefault && n.reflect && i === this._$Ej?.get(e) && !this.hasAttribute(a._$Eu(e, n)))) return;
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
le.elementStyles = [], le.shadowRootOptions = { mode: "open" }, le[ae("elementProperties")] = /* @__PURE__ */ new Map(), le[ae("finalized")] = /* @__PURE__ */ new Map(), ie?.({ ReactiveElement: le }), (_.reactiveElementVersions ??= []).push("2.1.2");
// node_modules/lit-html/lit-html.js
var v = globalThis, ue = (e) => e, de = v.trustedTypes, fe = de ? de.createPolicy("lit-html", { createHTML: (e) => e }) : void 0, pe = "$lit$", y = `lit$${Math.random().toFixed(9).slice(2)}$`, me = "?" + y, he = `<${me}>`, ge = document, _e = () => ge.createComment(""), ve = (e) => e === null || typeof e != "object" && typeof e != "function", ye = Array.isArray, be = (e) => ye(e) || typeof e?.[Symbol.iterator] == "function", xe = "[ 	\n\f\r]", Se = /<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g, Ce = /-->/g, we = />/g, Te = RegExp(`>|${xe}(?:([^\\s"'>=/]+)(${xe}*=${xe}*(?:[^ \t\n\f\r"'\`<>=]|("|')|))|$)`, "g"), Ee = /'/g, De = /"/g, Oe = /^(?:script|style|textarea|title)$/i, ke = (e) => (t, ...n) => ({
	_$litType$: e,
	strings: t,
	values: n
}), b = ke(1), x = ke(2), S = Symbol.for("lit-noChange"), C = Symbol.for("lit-nothing"), Ae = /* @__PURE__ */ new WeakMap(), je = ge.createTreeWalker(ge, 129);
function Me(e, t) {
	if (!ye(e) || !e.hasOwnProperty("raw")) throw Error("invalid template strings array");
	return fe === void 0 ? t : fe.createHTML(t);
}
var Ne = (e, t) => {
	let n = e.length - 1, r = [], i, a = t === 2 ? "<svg>" : t === 3 ? "<math>" : "", o = Se;
	for (let t = 0; t < n; t++) {
		let n = e[t], s, c, l = -1, u = 0;
		for (; u < n.length && (o.lastIndex = u, c = o.exec(n), c !== null);) u = o.lastIndex, o === Se ? c[1] === "!--" ? o = Ce : c[1] === void 0 ? c[2] === void 0 ? c[3] !== void 0 && (o = Te) : (Oe.test(c[2]) && (i = RegExp("</" + c[2], "g")), o = Te) : o = we : o === Te ? c[0] === ">" ? (o = i ?? Se, l = -1) : c[1] === void 0 ? l = -2 : (l = o.lastIndex - c[2].length, s = c[1], o = c[3] === void 0 ? Te : c[3] === "\"" ? De : Ee) : o === De || o === Ee ? o = Te : o === Ce || o === we ? o = Se : (o = Te, i = void 0);
		let d = o === Te && e[t + 1].startsWith("/>") ? " " : "";
		a += o === Se ? n + he : l >= 0 ? (r.push(s), n.slice(0, l) + pe + n.slice(l) + y + d) : n + y + (l === -2 ? t : d);
	}
	return [Me(e, a + (e[n] || "<?>") + (t === 2 ? "</svg>" : t === 3 ? "</math>" : "")), r];
}, Pe = class e {
	constructor({ strings: t, _$litType$: n }, r) {
		let i;
		this.parts = [];
		let a = 0, o = 0, s = t.length - 1, c = this.parts, [l, u] = Ne(t, n);
		if (this.el = e.createElement(l, r), je.currentNode = this.el.content, n === 2 || n === 3) {
			let e = this.el.content.firstChild;
			e.replaceWith(...e.childNodes);
		}
		for (; (i = je.nextNode()) !== null && c.length < s;) {
			if (i.nodeType === 1) {
				if (i.hasAttributes()) for (let e of i.getAttributeNames()) if (e.endsWith(pe)) {
					let t = u[o++], n = i.getAttribute(e).split(y), r = /([.?@])?(.*)/.exec(t);
					c.push({
						type: 1,
						index: a,
						name: r[2],
						strings: n,
						ctor: r[1] === "." ? ze : r[1] === "?" ? Be : r[1] === "@" ? Ve : Re
					}), i.removeAttribute(e);
				} else e.startsWith(y) && (c.push({
					type: 6,
					index: a
				}), i.removeAttribute(e));
				if (Oe.test(i.tagName)) {
					let e = i.textContent.split(y), t = e.length - 1;
					if (t > 0) {
						i.textContent = de ? de.emptyScript : "";
						for (let n = 0; n < t; n++) i.append(e[n], _e()), je.nextNode(), c.push({
							type: 2,
							index: ++a
						});
						i.append(e[t], _e());
					}
				}
			} else if (i.nodeType === 8) {
				if (i.data === me) c.push({
					type: 2,
					index: a
				});
				else {
					let e = -1;
					for (; (e = i.data.indexOf(y, e + 1)) !== -1;) c.push({
						type: 7,
						index: a
					}), e += y.length - 1;
				}
			}
			a++;
		}
	}
	static createElement(e, t) {
		let n = ge.createElement("template");
		return n.innerHTML = e, n;
	}
};
function Fe(e, t, n = e, r) {
	if (t === S) return t;
	let i = r === void 0 ? n._$Cl : n._$Co?.[r], a = ve(t) ? void 0 : t._$litDirective$;
	return i?.constructor !== a && (i?._$AO?.(!1), a === void 0 ? i = void 0 : (i = new a(e), i._$AT(e, n, r)), r === void 0 ? n._$Cl = i : (n._$Co ??= [])[r] = i), i !== void 0 && (t = Fe(e, i._$AS(e, t.values), i, r)), t;
}
var Ie = class {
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
		let { el: { content: t }, parts: n } = this._$AD, r = (e?.creationScope ?? ge).importNode(t, !0);
		je.currentNode = r;
		let i = je.nextNode(), a = 0, o = 0, s = n[0];
		for (; s !== void 0;) {
			if (a === s.index) {
				let t;
				s.type === 2 ? t = new Le(i, i.nextSibling, this, e) : s.type === 1 ? t = new s.ctor(i, s.name, s.strings, this, e) : s.type === 6 && (t = new He(i, this, e)), this._$AV.push(t), s = n[++o];
			}
			a !== s?.index && (i = je.nextNode(), a++);
		}
		return je.currentNode = ge, r;
	}
	p(e) {
		let t = 0;
		for (let n of this._$AV) n !== void 0 && (n.strings === void 0 ? n._$AI(e[t]) : (n._$AI(e, n, t), t += n.strings.length - 2)), t++;
	}
}, Le = class e {
	get _$AU() {
		return this._$AM?._$AU ?? this._$Cv;
	}
	constructor(e, t, n, r) {
		this.type = 2, this._$AH = C, this._$AN = void 0, this._$AA = e, this._$AB = t, this._$AM = n, this.options = r, this._$Cv = r?.isConnected ?? !0;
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
		e = Fe(this, e, t), ve(e) ? e === C || e == null || e === "" ? (this._$AH !== C && this._$AR(), this._$AH = C) : e !== this._$AH && e !== S && this._(e) : e._$litType$ === void 0 ? e.nodeType === void 0 ? be(e) ? this.k(e) : this._(e) : this.T(e) : this.$(e);
	}
	O(e) {
		return this._$AA.parentNode.insertBefore(e, this._$AB);
	}
	T(e) {
		this._$AH !== e && (this._$AR(), this._$AH = this.O(e));
	}
	_(e) {
		this._$AH !== C && ve(this._$AH) ? this._$AA.nextSibling.data = e : this.T(ge.createTextNode(e)), this._$AH = e;
	}
	$(e) {
		let { values: t, _$litType$: n } = e, r = typeof n == "number" ? this._$AC(e) : (n.el === void 0 && (n.el = Pe.createElement(Me(n.h, n.h[0]), this.options)), n);
		if (this._$AH?._$AD === r) this._$AH.p(t);
		else {
			let e = new Ie(r, this), n = e.u(this.options);
			e.p(t), this.T(n), this._$AH = e;
		}
	}
	_$AC(e) {
		let t = Ae.get(e.strings);
		return t === void 0 && Ae.set(e.strings, t = new Pe(e)), t;
	}
	k(t) {
		ye(this._$AH) || (this._$AH = [], this._$AR());
		let n = this._$AH, r, i = 0;
		for (let a of t) i === n.length ? n.push(r = new e(this.O(_e()), this.O(_e()), this, this.options)) : r = n[i], r._$AI(a), i++;
		i < n.length && (this._$AR(r && r._$AB.nextSibling, i), n.length = i);
	}
	_$AR(e = this._$AA.nextSibling, t) {
		for (this._$AP?.(!1, !0, t); e !== this._$AB;) {
			let t = ue(e).nextSibling;
			ue(e).remove(), e = t;
		}
	}
	setConnected(e) {
		this._$AM === void 0 && (this._$Cv = e, this._$AP?.(e));
	}
}, Re = class {
	get tagName() {
		return this.element.tagName;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	constructor(e, t, n, r, i) {
		this.type = 1, this._$AH = C, this._$AN = void 0, this.element = e, this.name = t, this._$AM = r, this.options = i, n.length > 2 || n[0] !== "" || n[1] !== "" ? (this._$AH = Array(n.length - 1).fill(/* @__PURE__ */ new String()), this.strings = n) : this._$AH = C;
	}
	_$AI(e, t = this, n, r) {
		let i = this.strings, a = !1;
		if (i === void 0) e = Fe(this, e, t, 0), a = !ve(e) || e !== this._$AH && e !== S, a && (this._$AH = e);
		else {
			let r = e, o, s;
			for (e = i[0], o = 0; o < i.length - 1; o++) s = Fe(this, r[n + o], t, o), s === S && (s = this._$AH[o]), a ||= !ve(s) || s !== this._$AH[o], s === C ? e = C : e !== C && (e += (s ?? "") + i[o + 1]), this._$AH[o] = s;
		}
		a && !r && this.j(e);
	}
	j(e) {
		e === C ? this.element.removeAttribute(this.name) : this.element.setAttribute(this.name, e ?? "");
	}
}, ze = class extends Re {
	constructor() {
		super(...arguments), this.type = 3;
	}
	j(e) {
		this.element[this.name] = e === C ? void 0 : e;
	}
}, Be = class extends Re {
	constructor() {
		super(...arguments), this.type = 4;
	}
	j(e) {
		this.element.toggleAttribute(this.name, !!e && e !== C);
	}
}, Ve = class extends Re {
	constructor(e, t, n, r, i) {
		super(e, t, n, r, i), this.type = 5;
	}
	_$AI(e, t = this) {
		if ((e = Fe(this, e, t, 0) ?? C) === S) return;
		let n = this._$AH, r = e === C && n !== C || e.capture !== n.capture || e.once !== n.once || e.passive !== n.passive, i = e !== C && (n === C || r);
		r && this.element.removeEventListener(this.name, this, n), i && this.element.addEventListener(this.name, this, e), this._$AH = e;
	}
	handleEvent(e) {
		typeof this._$AH == "function" ? this._$AH.call(this.options?.host ?? this.element, e) : this._$AH.handleEvent(e);
	}
}, He = class {
	constructor(e, t, n) {
		this.element = e, this.type = 6, this._$AN = void 0, this._$AM = t, this.options = n;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	_$AI(e) {
		Fe(this, e);
	}
}, Ue = {
	M: pe,
	P: y,
	A: me,
	C: 1,
	L: Ne,
	R: Ie,
	D: be,
	V: Fe,
	I: Le,
	H: Re,
	N: Be,
	U: Ve,
	B: ze,
	F: He
}, We = v.litHtmlPolyfillSupport;
We?.(Pe, Le), (v.litHtmlVersions ??= []).push("3.3.3");
var Ge = (e, t, n) => {
	let r = n?.renderBefore ?? t, i = r._$litPart$;
	if (i === void 0) {
		let e = n?.renderBefore ?? null;
		r._$litPart$ = i = new Le(t.insertBefore(_e(), e), e, void 0, n ?? {});
	}
	return i._$AI(e), i;
}, Ke = globalThis, w = class extends le {
	constructor() {
		super(...arguments), this.renderOptions = { host: this }, this._$Do = void 0;
	}
	createRenderRoot() {
		let e = super.createRenderRoot();
		return this.renderOptions.renderBefore ??= e.firstChild, e;
	}
	update(e) {
		let t = this.render();
		this.hasUpdated || (this.renderOptions.isConnected = this.isConnected), super.update(e), this._$Do = Ge(t, this.renderRoot, this.renderOptions);
	}
	connectedCallback() {
		super.connectedCallback(), this._$Do?.setConnected(!0);
	}
	disconnectedCallback() {
		super.disconnectedCallback(), this._$Do?.setConnected(!1);
	}
	render() {
		return S;
	}
};
w._$litElement$ = !0, w.finalized = !0, Ke.litElementHydrateSupport?.({ LitElement: w });
var qe = Ke.litElementPolyfillSupport;
qe?.({ LitElement: w }), (Ke.litElementVersions ??= []).push("4.2.2");
// node_modules/@lit/reactive-element/decorators/property.js
var Je = {
	attribute: !0,
	type: String,
	converter: oe,
	reflect: !1,
	hasChanged: se
}, Ye = (e = Je, t, n) => {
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
function T(e) {
	return (t, n) => typeof n == "object" ? Ye(e, t, n) : ((e, t, n) => {
		let r = t.hasOwnProperty(n);
		return t.constructor.createProperty(n, e), r ? Object.getOwnPropertyDescriptor(t, n) : void 0;
	})(e, t, n);
}
// node_modules/@lit/reactive-element/decorators/state.js
function E(e) {
	return T({
		...e,
		state: !0,
		attribute: !1
	});
}
// src/format.ts
var Xe = "−", Ze = /* @__PURE__ */ new Map(), Qe = /* @__PURE__ */ new Map();
function $e(e, t) {
	let n = `${e}|${JSON.stringify(t)}`, r = Ze.get(n);
	return r || (r = new Intl.DateTimeFormat(e, t), Ze.set(n, r)), r;
}
function et(e, t) {
	let n = `${e}|${JSON.stringify(t)}`, r = Qe.get(n);
	return r || (r = new Intl.NumberFormat(e, t), Qe.set(n, r)), r;
}
function D(e, t, n) {
	return et(t, {
		minimumFractionDigits: n,
		maximumFractionDigits: n
	}).format(e);
}
function O(e, t) {
	let n = et(t, {
		style: "currency",
		currency: "EUR",
		minimumFractionDigits: 2,
		maximumFractionDigits: 2
	}).format(Math.abs(e));
	return e < 0 ? Xe + n : n;
}
function k(e, t) {
	return `${D(Math.round(Math.abs(e)), t, 0)} W`;
}
function tt(e, t) {
	return (e > 0 ? "+" : e < 0 ? Xe : "") + k(e, t);
}
function A(e, t, n = 1) {
	return `${D(e, t, n)} kWh`;
}
function j(e, t) {
	return `${D(Math.round(e), t, 0)} %`;
}
function M(e, t, n) {
	return $e(t, {
		hour: "2-digit",
		minute: "2-digit",
		hour12: !1,
		timeZone: n
	}).format(new Date(e));
}
function N(e, t, n) {
	return $e(t, {
		weekday: "short",
		day: "numeric",
		month: "short",
		timeZone: n
	}).format(new Date(e));
}
function nt(e, t) {
	return Math.max(0, Math.round((new Date(e).getTime() - t) / 6e4));
}
function P(e, t, n) {
	let r = $e("en-CA", {
		year: "numeric",
		month: "2-digit",
		day: "2-digit",
		timeZone: n
	});
	return r.format(new Date(e)) === r.format(new Date(t));
}
// src/i18n.ts
var rt = {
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
function it(e) {
	return e?.toLowerCase().startsWith("nl") ? "nl" : "en";
}
function F(e, t, n = {}) {
	let r = (e) => {
		let n = e;
		for (let e of t.split(".")) {
			if (typeof n != "object" || !n) return;
			n = n[e];
		}
		return typeof n == "string" ? n : void 0;
	};
	return (r(rt[e]) ?? r(rt.en) ?? t).replace(/\{(\w+)\}/g, (e, t) => t in n ? String(n[t]) : e);
}
// src/airco.ts
function at(e, t) {
	let n = e ?? "airco";
	return n === "other" ? F(t, "aircos.kind_text_other") : F(t, `aircos.kinds.${n}`);
}
function ot(e, t, n) {
	let r = (e[t]?.name ?? "").trim();
	if (r) return r;
	let i = e[t]?.kind ?? "airco", a = e.map((e, t) => ({
		k: e.kind ?? "airco",
		j: t
	})).filter((e) => e.k === i), o = at(i, n);
	return a.length > 1 ? `${o} ${a.findIndex((e) => e.j === t) + 1}` : o;
}
function st(e, t) {
	let n = new Set(e.map((e) => e.kind ?? "airco")), [r] = [...n];
	return n.size === 1 && r !== "other" ? F(t, `aircos.kinds_head.${r}`) : F(t, "aircos.n_consumers", { n: Math.max(e.length, 2) });
}
var ct = 10;
function lt(e, t) {
	if (!e) return !1;
	let n = e.items?.find((e) => e.id === t);
	return n ? n.active && n.power_w < ct && (n.power_source ?? "counter") === "counter" : !e.items?.length && t === "airco" && e.active && e.power_w < ct;
}
var ut = /* @__PURE__ */ new Set(["idle", "off"]);
function dt(e, t) {
	return k(e, t);
}
function ft(e, t, n) {
	if (!e) return null;
	let r = e.items ?? [], i = r.length > 1, a = r.filter((e) => e.active), o = a.length === 1 ? a[0] : r.length === 1 ? r[0] : null, s = o ? ot(r, r.indexOf(o), t) : at("airco", t), c = (o?.kind ?? (r.length ? null : "airco")) === "airco" ? e.mode === "heat" ? "heat" : e.mode === "cool" ? "cool" : null : null;
	if (e.active) {
		let o = i && a.length !== 1, l = e.power_w > 0 ? o ? F(t, "airco.blocked_many", {
			who: st(a.length ? a : r, t),
			kw: dt(e.power_w, n)
		}) : F(t, "airco.blocked", {
			name: s,
			kw: dt(e.power_w, n)
		}) : o ? F(t, "airco.blocked_many_unknown", { who: st(a.length ? a : r, t) }) : F(t, "airco.blocked_on", { name: s });
		e.excluded_w > 0 && e.excluded_w < e.power_w - 50 && (l += ` ${F(t, "airco.kept_off", { kw: dt(e.excluded_w, n) })}`);
		let u = e.quality === "fading" || e.quality === "starting" ? F(t, "airco.estimate_more", { kwh: new Intl.NumberFormat(n, { maximumFractionDigits: 2 }).format(e.last_step_kwh || .25) }) : null, d = o ? r.map((e, t) => ({
			a: e,
			i: t
		})).filter(({ a: e }) => e.active).map(({ a: i, i: a }) => `${ot(r, a, t)} ${lt(e, i.id) ? F(t, "airco.on_pending") : dt(i.power_w, n)}`).join(" · ") : null, f = !i && e.power_w <= 0;
		return {
			text: l,
			allowed: !1,
			estimate: f ? null : u,
			icon: c,
			detail: d,
			pending: f
		};
	}
	return e.has_climate && e.mode && e.mode !== "off" && e.action && !ut.has(e.action) ? {
		text: F(t, "airco.allowed", { mode: F(t, `settings.options.${e.mode}`).toLowerCase() }),
		allowed: !0,
		estimate: null,
		icon: c
	} : null;
}
// src/plan.ts
function pt(e, t) {
	return Math.max(0, Math.min(100, (e - t.lo) / (t.hi - t.lo) * 100));
}
function mt(e, t, n) {
	if (!t?.length) return [];
	let r = new Map(t.map((e) => [new Date(e.start).getTime(), e])), i = [], a = [], o = () => {
		if (a.length) {
			let e = (e) => (100 - pt(e, n)).toFixed(2), t = a.map(({ i: t, f: n }) => `${t + .5},${e(n.buy)}`).join(" "), r = a.map(({ i: t, f: n }) => `${t + .5},${e(n.buy_high)}`), o = a.map(({ i: t, f: n }) => `${t + .5},${e(n.buy_low)}`).reverse();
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
function ht(e) {
	return e.mode === "use" ? "fc_used" : e.compare?.first_action_differs ? "fc_would" : "fc_info";
}
function gt(e, t, n) {
	if (!e?.length) return [];
	let r = new Set(t.map((e) => I(e.start, n))), i = /* @__PURE__ */ new Map();
	for (let t of e) {
		let e = I(t.start, n);
		r.has(e) || i.set(e, [...i.get(e) ?? [], t]);
	}
	return [...i.entries()].map(([e, t]) => ({
		day: e,
		avg: t.reduce((e, t) => e + t.buy, 0) / t.length,
		max: t.reduce((e, t) => t.buy > e.buy ? t : e),
		min: t.reduce((e, t) => t.buy < e.buy ? t : e)
	}));
}
var I = (e, t) => $e("en-CA", {
	year: "numeric",
	month: "2-digit",
	day: "2-digit",
	timeZone: t
}).format(new Date(e));
function _t(e, t) {
	let n = [];
	for (let r of e) {
		let e = I(r.start, t);
		n[n.length - 1] !== e && n.push(e);
	}
	return n;
}
function vt(e, t, n) {
	if (t === "both") return e;
	let r = _t(e, n)[t === "today" ? 0 : 1];
	return r ? e.filter((e) => I(e.start, n) === r) : [];
}
function yt(e, t, n) {
	let r = _t(e, n)[t];
	return r ? e.filter((e) => I(e.start, n) === r) : [];
}
function bt(e) {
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
function xt(e, t = Date.now()) {
	let n = e.findIndex((e) => !e.past);
	if (n !== 0) return n;
	let r = new Date(e[0].start).getTime();
	return t >= r && t < r + 9e5 ? 0 : -1;
}
function St(e) {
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
function Ct(e) {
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
function wt(e, t) {
	let n = t.hi - t.lo, r = Math.min(e, 0), i = Math.max(e, 0);
	return {
		bottom: (r - t.lo) / n * 100,
		height: Math.max((i - r) / n * 100, .8)
	};
}
function Tt(e, t, n) {
	let r = $e("en-GB", {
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
function Et(e, t) {
	let n = xt(e), r = [];
	if (n >= 0 && t !== null) r.push(`${n},${(100 - t).toFixed(1)}`);
	else if (n < 0) {
		let t = e.find((e) => !e.past && e.soc !== null);
		t && t.soc !== null && r.push(`0,${(100 - t.soc).toFixed(1)}`);
	}
	return e.forEach((e, t) => {
		!e.past && e.soc !== null && r.push(`${t + 1},${(100 - e.soc).toFixed(1)}`);
	}), r.join(" ");
}
function Dt(e, t) {
	let n = xt(e), r = [], i = [];
	return e.forEach((e, t) => {
		e.past && (e.soc === null ? (i.length && r.push(i), i = []) : i.push(`${t + 1},${(100 - e.soc).toFixed(1)}`));
	}), i.length && (n >= 0 && t !== null && i[i.length - 1].startsWith(`${n},`) && i.push(`${n},${(100 - t).toFixed(1)}`), r.push(i)), r.filter((e) => e.length > 1).map((e) => e.join(" "));
}
function Ot(e, t) {
	let n = new Date(t).getTime();
	return e.filter((e) => new Date(e.end).getTime() > n);
}
function kt(e, t, n, r, i) {
	let a = Ot(e, n);
	if (t === "both") return a;
	let o = t === "today" ? I(n, i) : r;
	return o ? a.filter((e) => {
		let t = I(e.start, i), n = I((/* @__PURE__ */ new Date(new Date(e.end).getTime() - 1)).toISOString(), i);
		return t <= o && o <= n;
	}) : [];
}
function At(e) {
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
function jt(e, t) {
	return e <= .005 ? null : Math.round((t - e) / e * 100);
}
function Mt(e, t) {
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
function Nt(e, t) {
	let n = e.filter((e) => !e.past && e.sell !== null && e.sell < 0);
	if (!n.length) return null;
	let r = _t(e, t)[0], i = n.some((e) => I(e.start, t) === r), a = n.some((e) => I(e.start, t) !== r);
	return {
		hours: n.length / 4,
		cost: n.reduce((e, t) => e + (t.export_cost ?? 0), 0),
		when: i && a ? "both" : i ? "today" : "tomorrow"
	};
}
var Pt = .1;
function Ft(e, t) {
	let n = e.filter((e) => (e.solar_kwh ?? 0) >= Pt);
	if (!n.length) return null;
	let r = n.reduce((e, t) => e + (t.solar_kwh ?? 0), 0), i = (e) => n.some((t) => e >= new Date(t.start).getTime() && e < new Date(t.end).getTime()), a = t.filter((e) => {
		let t = new Date(e.start).getTime(), n = (e.load ?? 0) + (e.excluded ?? 0) + (e.appliances ?? 0);
		return i(t) && e.solar !== null && e.solar > n;
	});
	return {
		start: a.length ? a[0].start : n[0].start,
		end: a.length ? new Date(new Date(a[a.length - 1].start).getTime() + 9e5).toISOString() : n[n.length - 1].end,
		kwh: r
	};
}
var It = .1;
function Lt(e, t, n = It) {
	let r = /* @__PURE__ */ new Map();
	for (let n of e) {
		if (n.buy === null) continue;
		let e = I(n.start, t), i = r.get(e);
		i ? i.push(n.buy) : r.set(e, [n.buy]);
	}
	let i = new Map([...r].map(([e, t]) => [e, {
		mean: t.reduce((e, t) => e + t, 0) / t.length,
		lo: Math.min(...t),
		hi: Math.max(...t)
	}])), a = /* @__PURE__ */ new Map();
	for (let r of e) {
		if (r.buy === null) continue;
		let e = i.get(I(r.start, t));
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
var Rt = ["#65A982", "#238B57"], zt = ["#D77979", "#C74747"];
function Bt(e) {
	if (!e || e.band === "mid") return null;
	let t = e.k < .5 ? 0 : 1;
	return (e.band === "cheap" ? Rt : zt)[t];
}
function Vt(e) {
	if (!e.some((e) => e.solar !== null)) return null;
	let t = 0, n = 0;
	for (let r of e) t += r.solar ?? 0, r.past || (n += r.solar ?? 0);
	return {
		total: t,
		rest: n
	};
}
// src/theme.ts
var Ht = u`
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
function L(e) {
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
function R(e, t, n, r) {
	var i = arguments.length, a = i < 3 ? t : r === null ? r = Object.getOwnPropertyDescriptor(t, n) : r, o;
	if (typeof Reflect == "object" && typeof Reflect.decorate == "function") a = Reflect.decorate(e, t, n, r);
	else for (var s = e.length - 1; s >= 0; s--) (o = e[s]) && (a = (i < 3 ? o(a) : i > 3 ? o(t, n, a) : o(t, n)) || a);
	return i > 3 && a && Object.defineProperty(t, n, a), a;
}
// src/prices-plan.ts
var Ut = "zephyr.period", Wt = (e, t) => et(t, { maximumFractionDigits: 2 }).format(e), Gt = [
	["today", "plan.today"],
	["tomorrow", "plan.tomorrow"],
	["both", "plan.both"]
];
function Kt() {
	try {
		let e = window.localStorage.getItem(Ut);
		return e === "tomorrow" || e === "both" ? e : "today";
	} catch {
		return "today";
	}
}
var z = class extends w {
	constructor(...e) {
		super(...e), this.uiLang = "en", this.locale = "en", this.timeZone = "UTC", this.narrow = !1, this.runs = [], this.embedded = !1, this.opts = {}, this.period = Kt(), this.sel = null, this.fcInfo = !1, this.scrolledFor = "";
	}
	tr(e, t = {}) {
		return F(this.uiLang, e, t);
	}
	pick(e) {
		this.period = e, this.dispatchEvent(new CustomEvent("zephyr-period", {
			detail: e,
			bubbles: !0,
			composed: !0
		})), this.sel = null, this.scrolledFor = "";
		try {
			window.localStorage.setItem(Ut, e);
		} catch {}
	}
	updated(e) {
		let t = this.renderRoot.querySelector(".scroll"), n = this.visible(), r = `${this.period}|${this.view?.now ?? ""}`;
		if (!t || t.scrollWidth <= t.clientWidth || this.scrolledFor === r) return;
		this.scrolledFor = r;
		let i = xt(n);
		i > 0 && (t.scrollLeft = Math.max(0, i - 8) / n.length * t.scrollWidth);
	}
	visible() {
		return this.view ? vt(this.view.quarters, this.period, this.timeZone) : [];
	}
	render() {
		let e = this.view;
		if (!e) return b`<section class="card">
        <div class="skeleton" aria-hidden="true"></div>
      </section>`;
		let t = this.visible(), n = yt(e.quarters, 0, this.timeZone), r = yt(e.quarters, 1, this.timeZone), i = bt(n), a = bt(r), o = xt(e.quarters), s = o >= 0 ? e.quarters[o] : void 0, c = this.period === "today" ? "plan.title_today" : this.period === "tomorrow" ? "plan.title_tomorrow" : "plan.title_both";
		return this.embedded ? this.renderEmbedded(e, t) : b`<section class="card" aria-label=${this.tr("plan.title")}>
      <div class="head">
        <h2>
          ${this.tr("plan.title")} · ${this.tr(c)}
          ${e.price_forecast?.slots.length ? b`<button
                  type="button"
                  class=${this.fcInfo ? "info on" : "info"}
                  aria-expanded=${this.fcInfo ? "true" : "false"}
                  aria-label=${this.tr("plan.fc_info_label")}
                  @click=${() => this.fcInfo = !this.fcInfo}
                >
                  i
                </button>` : C}
        </h2>
        <div class="tabs" role="group" aria-label=${this.tr("plan.period")}>
          ${Gt.map(([e, t]) => b`<button
                type="button"
                class=${this.period === e ? "on" : ""}
                aria-pressed=${this.period === e ? "true" : "false"}
                @click=${() => this.pick(e)}
              >
                ${this.tr(t)}
              </button>`)}
        </div>
      </div>
      ${this.fcInfo ? this.forecastInfo(e) : C}
      <div class="prices">
        <div class="cell now">
          <span class="cap"
            >${this.tr("plan.now", { time: s ? M(s.start, this.locale, this.timeZone) : "–" })}</span
          >
          <span class="value"
            >${s?.buy == null ? "–" : O(s.buy, this.locale)}</span
          >
          <span class="sub">${this.tr("plan.per_kwh")}</span>
        </div>
        ${this.statCell(n, i, "plan.today")}
        ${this.statCell(r, a, "plan.tomorrow", !0)}
      </div>
      ${this.notes(e, a)}${this.forecastNotes(e, t)}
      ${t.length ? this.chart(t) : b`<p class="empty">${this.tr("plan.no_quarters")}</p>`}
      ${this.legend(t)}
      <slot></slot>
    </section>`;
	}
	renderEmbedded(e, t) {
		let n = xt(e.quarters), r = n >= 0 ? e.quarters[n] : void 0, i = bt(yt(e.quarters, 0, this.timeZone)), a = bt(yt(e.quarters, 1, this.timeZone)), o = (e) => e ? `${O(e.min.buy, this.locale)} – ${O(e.max.buy, this.locale)}` : null, s = this.opts.title ?? this.tr("card.prices_short"), c = this.opts.buttons ? b`<div
          class="cbuttons"
          role="group"
          aria-label=${this.tr("plan.period")}
        >
          ${Gt.map(([e, t]) => b`<button
                type="button"
                class=${this.period === e ? "on" : ""}
                aria-pressed=${this.period === e ? "true" : "false"}
                @click=${() => this.pick(e)}
              >
                ${this.tr(t)}
              </button>`)}
        </div>` : C;
		return b`<section
      class="card embedded compact"
      aria-label=${s || this.tr("card.prices_short")}
    >
      <div class="chead">
        <div class="ctop">
          <span
            >${s ? b`<b class="ctitle">${s}</b>` : C}
            <span class="cmuted">${this.tr("card.now_short")}</span>
            <b class="cnow"
              >${r?.buy == null ? "–" : O(r.buy, this.locale)}</b
            ></span
          >
          ${c}
        </div>
        <span class="cmuted cranges"
          >${i ? b`${this.tr("card.today_short")} <b>${o(i)}</b>` : C}
          ${i ? " · " : ""}${this.tr("card.tomorrow_short")}
          <b>${o(a) ?? this.tr("card.tomorrow_at")}</b></span
        >
      </div>
      ${t.length ? this.chart(t) : b`<p class="empty">${this.tr("plan.no_quarters")}</p>`}
    </section>`;
	}
	spreadText(e) {
		let t = e.max.buy, n = jt(e.avg, t);
		return n === null ? this.tr("plan.spread", { value: O(t - e.avg, this.locale) }) : this.tr("plan.spread", { value: `${n} %` });
	}
	statCell(e, t, n, r = !1) {
		let i = e.length ? N(e[0].start, this.locale, this.timeZone) : "";
		if (!t) return b`<div class="cell">
        <span class="cap">${this.tr(n)} · ${i}</span>
        <span class="value small">${this.tr("plan.unknown")}</span>
        <span class="sub">${r ? this.tr("plan.expected_at") : ""}</span>
      </div>`;
		let a = r && this.view?.tomorrow_known_at ? ` · ${this.tr("plan.known_at", { time: M(this.view.tomorrow_known_at, this.locale, this.timeZone) })}` : "";
		return b`<div class="cell">
      <span class="cap">${this.tr(n)} · ${i}</span>
      <span class="value"
        >${O(t.min.buy, this.locale)} –
        ${O(t.max.buy, this.locale)}<span
          class="spread"
          title=${this.tr("plan.spread_title")}
          >${this.spreadText(t)}</span
        ></span
      >
      <span class="sub"
        >${this.tr("plan.stats", {
			avg: O(t.avg, this.locale),
			low: M(t.min.start, this.locale, this.timeZone),
			high: M(t.max.start, this.locale, this.timeZone)
		})}${a}</span
      >
      ${this.sunLine(e, r)}
    </div>`;
	}
	sunLine(e, t) {
		let n = Vt(e);
		return n ? b`<span class="sub sun"
      ><span class="dot"></span>${this.tr(t ? "plan.sun_day" : "plan.sun_today", { kwh: A(n.total, this.locale) })}${!t && n.rest > .05 && n.rest < n.total - .05 ? ` · ${this.tr("plan.sun_rest", { kwh: A(n.rest, this.locale) })}` : ""}</span
    >` : C;
	}
	notes(e, t) {
		let n = [];
		if (e.state === "no_prices" && n.push(b`<p class="note warn">${this.tr("plan.no_prices")}</p>`), e.state === "price_reserve" && n.push(b`<p class="note">${this.tr("plan.reserve")}</p>`), !t && this.period !== "today") {
			let t = e.price_forecast, r = t?.mode === "use" && t.slots.length ? "plan.indicative_forecast" : "plan.indicative";
			n.push(b`<p class="note">
          ${this.tr(r, { name: t?.source?.name ?? "jeroen.nl" })}
        </p>`);
		}
		let r = e.curtail_mode === "curtail_off" ? Nt(e.quarters, this.timeZone) : null;
		return r && r.cost >= .01 && n.push(b`<p class="note warn negnote">
          ${this.tr(`plan.neg_${r.when}`, {
			hours: Wt(r.hours, this.locale),
			euro: O(r.cost, this.locale)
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
        </p>`), n.length ? b`${n}` : C;
	}
	forecastInfo(e) {
		let t = e.price_forecast?.value !== "mid";
		return b`<div class="fcinfo" role="note">
      <p>
        <span class="fsw fbar"></span
        >${this.tr(t ? "plan.fc_info_bar_low" : "plan.fc_info_bar_mid")}
      </p>
      <p><span class="fsw fdash"></span>${this.tr("plan.fc_info_line")}</p>
      <p><span class="fsw fband2"></span>${this.tr("plan.fc_info_band")}</p>
      ${t ? b`<p class="muted">${this.tr("plan.fc_info_careful")}</p>` : C}
    </div>`;
	}
	forecastNotes(e, t) {
		let n = e.price_forecast;
		if (!n || !n.slots.length) return C;
		let r = ht(n), i = b` · ${this.tr(`plan.${r}`, { action: this.tr(`plan.fc_action_${n.compare?.action_with ?? "H"}`) })} ·
      <span class="src"
        >${this.tr("plan.fc_source", { name: n.source.name })}</span
      >`, a = gt(n.slots, t, this.timeZone);
		return a.length ? b`${a.map((e, t) => b`<p class="fcline">
          <b
            >${this.tr("plan.fc_label")}
            ${N(e.max.start, this.locale, this.timeZone)}</b
          >
          · ${O(e.min.buy, this.locale)} – ${O(e.max.buy, this.locale)} ·
          ${this.tr("plan.fc_stats", {
			avg: O(e.avg, this.locale),
			lowat: M(e.min.start, this.locale, this.timeZone),
			at: M(e.max.start, this.locale, this.timeZone)
		})}${t === a.length - 1 ? i : C}
        </p>`)}` : b`<p class="fcline">
        <b>${this.tr("plan.fc_label")}</b>${i}
      </p>`;
	}
	chart(e) {
		let t = e.length, n = Lt(this.view?.quarters ?? e, this.timeZone), r = Ct(e), i = e.length ? new Date(e[0].start).getTime() : 0, a = e.length ? new Date(e[t - 1].start).getTime() : 0;
		for (let e of this.view?.price_forecast?.slots ?? []) {
			let t = new Date(e.start).getTime();
			t >= i && t <= a && (r.hi = Math.max(r.hi, Math.ceil(e.buy_high * 20) / 20));
		}
		let o = xt(e), s = (e) => `${(e / t * 100).toFixed(3)}%`, c = _t(e, this.timeZone), l = c.length > 1 ? new Date(yt(e, 1, this.timeZone)[0].start).getTime() : null, u = l === null ? -1 : e.findIndex((e) => new Date(e.start).getTime() >= l), d = [];
		for (let t = 0; t < c.length; t++) {
			let n = bt(yt(e, t, this.timeZone));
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
		let f = this.embedded, p = Tt(e, f ? this.period === "both" ? 12 : 6 : this.period === "both" ? 6 : 3, this.timeZone), m = this.sel !== null && this.sel < t ? this.sel : null, h = Et(e, this.view?.soc_now ?? null), g = Dt(e, this.view?.soc_now ?? null), ee = r.lo < 0 ? (0 - r.lo) / (r.hi - r.lo) * 100 : null;
		return b`<div class="scroll">
      <div class="chart ${t > 100 ? "wide" : ""} ${f ? "compact" : ""}">
        <div class="axis left" aria-hidden="true">
          <span>${O(r.hi, this.locale)}</span
          ><span>${O((r.hi + r.lo) / 2, this.locale)}</span
          ><span>${O(r.lo, this.locale)}</span>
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
          ${ee === null ? C : b`<div class="zero" style="bottom:${ee}%"></div>`}
          ${e.map((e, t) => {
			if (e.buy === null) return C;
			let i = wt(e.buy, r), a = `bar${e.past ? " past" : ""}${e.indicative ? " ind" : ""}${t === o ? " cur" : ""}${t === m ? " focus" : ""}`, c = t === o || t === m ? null : Bt(n.get(e.start)), l = e.sell !== null && e.sell < 0 ? wt(e.sell, r) : null;
			return b`<div
                class=${a}
                style="left:${s(t)};width:${s(1)};bottom:${i.bottom}%;height:${i.height}%${c ? `;--bar:${c}` : ""}"
              ></div>
              ${l ? b`<div class=${`neg${e.past ? " past" : ""}`} style="left:${s(t)};width:${s(1)};bottom:${l.bottom}%;height:${l.height}%"></div>` : C}
              ${(e.curtail_kwh ?? 0) > 0 ? b`<span class="cut" style="left:${s(t + .5)}" title=${this.tr("plan.curtail_mark")}></span>` : C}`;
		})}
          <svg
            viewBox="0 0 ${t} 100"
            preserveAspectRatio="none"
            aria-hidden="true"
          >
            ${mt(e, this.view?.price_forecast?.slots, r).map((e) => x`<polygon class="fband" points=${e.band}></polygon><polyline class="fline" points=${e.line}></polyline>`)}
            ${g.map((e) => x`<polyline class="halo" points=${e}></polyline><polyline class="soc measured" points=${e}></polyline>`)}
            ${h ? x`<polyline class="halo" points=${h}></polyline><polyline class="soc" points=${h}></polyline>` : C}
          </svg>
          ${u > 0 ? b`<div class="split" style="left:${s(u)}"></div>
                  <span class="dayname" style="left:calc(${s(u)} + 6px)"
                    >${N(e[u].start, this.locale, this.timeZone)}</span
                  >` : C}
          ${d.map(({ q: e, i: n }) => {
			let i = Math.min(94, Math.max(6, (n + .5) / t * 100)), a = wt(e.buy, r);
			return b`<span
              class="mark"
              style="left:${i}%;bottom:calc(${a.bottom + a.height}% + 6px)"
              >${O(e.buy, this.locale)} ·
              ${M(e.start, this.locale, this.timeZone)}</span
            >`;
		})}
          ${o >= 0 ? b`<div class="nowline" style="left:${s(o)}"></div>
                  <span class="nowpill" style="left:${s(o)}"
                    >${this.tr("plan.now_short")}</span
                  >` : C}
          ${m === null ? C : this.tooltip(e[m], m, t)}
        </div>
        <div
          class="band"
          aria-hidden="true"
          ?hidden=${this.embedded && this.opts.lane === !1}
        >
          ${St(e).map((e) => b`<div
                class=${e.past ? "seg past" : "seg"}
                style="flex:${e.count} 1 0;background:${e.action ? L(e.action) : "transparent"}"
              ></div>`)}
        </div>
        ${this.embedded ? C : b`${this.sun(e)} ${this.runLane(e)}`}
        <div class="ticks" aria-hidden="true">
          ${p.map((t) => b`<span style="left:${s(t)}">${M(e[t].start, this.locale, this.timeZone)}</span>`)}
        </div>
      </div>
    </div>`;
	}
	runLane(e) {
		let t = Mt(e, this.runs);
		if (!t.length) return C;
		let n = e.length;
		return b`<div
      class="runlane"
      style="height:${(Math.max(...t.map((e) => e.row)) + 1) * 20}px"
      aria-label=${this.tr("plan.runs_label")}
    >
      ${t.map((e) => b`<div
            class="run"
            style="left:${(e.left / n * 100).toFixed(3)}%;width:${(e.width / n * 100).toFixed(3)}%;top:${e.row * 20}px"
            title=${e.name}
          >
            ${e.fixed ? "🔒 " : ""}${e.name}
          </div>`)}
    </div>`;
	}
	sun(e) {
		let t = At(e);
		return t ? b`<div class="sunlane" aria-hidden="true">
      ${t.map((e) => b`<div class="sq">
            ${e.height > 0 ? b`<i class=${`${e.past ? "" : "fut"}${e.over ? " over" : ""}`} style="height:${e.height}%"></i>` : C}
          </div>`)}
    </div>` : C;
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
		return b`<div class="tip" role="status" style=${i}>
      <strong
        >${N(e.start, this.locale, this.timeZone)}
        ${M(e.start, this.locale, this.timeZone)}</strong
      >
      ${e.buy === null ? b`<span>${this.tr("plan.unknown")}</span>` : b`<span
                >${this.tr("plan.tip_buy", { price: O(e.buy, this.locale) })}</span
              >
              <span class=${e.sell !== null && e.sell < 0 ? "negtext" : ""}
                >${this.tr("plan.tip_sell", { price: O(e.sell, this.locale) })}</span
              >
              ${(e.curtail_kwh ?? 0) > 0 ? b`<span
                      >${this.tr("plan.tip_curtail", {
			price: O(e.sell, this.locale),
			kwh: A(e.curtail_kwh ?? 0, this.locale, 1)
		})}</span
                    >` : (e.export_cost ?? 0) > 0 ? b`<span
                        >${this.tr("plan.tip_export_cost", { euro: O(e.export_cost ?? 0, this.locale) })}</span
                      >` : C}`}
      ${a ? b`<span>${a}</span>` : C}
      ${e.soc === null ? C : b`<span>${this.tr(e.past ? "plan.tip_soc_past" : "plan.tip_soc", { soc: j(e.soc, this.locale) })}</span>`}
      ${e.solar !== null && e.load !== null ? b`<span
              >${this.tr(e.past ? "plan.tip_energy_past" : "plan.tip_energy", {
			solar: A(e.solar, this.locale, 2),
			load: A(e.load, this.locale, 2)
		})}</span
            >` : C}
      ${e.excluded ? b`<span>${this.tr("plan.tip_airco", { kwh: A(e.excluded, this.locale, 2) })}</span>` : C}
      ${e.appliances ? b`<span>${this.tr("plan.tip_appliances", { kwh: A(e.appliances, this.locale, 2) })}</span>` : C}
    </div>`;
	}
	summary(e) {
		let t = bt(e);
		return t ? this.tr("plan.aria", {
			low: O(t.min.buy, this.locale),
			low_time: M(t.min.start, this.locale, this.timeZone),
			high: O(t.max.buy, this.locale),
			high_time: M(t.max.start, this.locale, this.timeZone)
		}) : this.tr("plan.title");
	}
	legend(e = []) {
		let t = e.some((e) => e.sell !== null && e.sell < 0), n = (e, t, n = "sw") => b`<span class="li"
        ><span class=${n} style="background:${e}"></span
        >${this.tr(t)}</span
      >`;
		return b`<div class="legend">
      <span class="li"
        ><span
          class="sw"
          style="background:${Bt({
			band: "cheap",
			k: .6
		})}"
        ></span
        ><span class="sw" style="background:var(--z-bar)"></span
        ><span
          class="sw"
          style="background:${Bt({
			band: "dear",
			k: .6
		})}"
        ></span
        >${this.tr("plan.legend_price_bands")}</span
      >
      ${n(L("charge"), "action.charge")}
      ${n(L("deliver"), "action.deliver")}
      ${n(L("hold"), "action.hold")}
      ${n(L("export"), "action.export")}
      ${e.some((e) => e.action === "hold_export") ? n(L("hold_export"), "action.hold_export") : C}
      ${e.some((e) => e.empty && !e.past) ? n(L("empty"), "plan.legend_empty") : C}
      ${n("var(--z-solar)", "plan.legend_solar")}
      ${n("var(--z-solar-over)", "plan.legend_solar_over")}
      ${t ? n("var(--z-red, #d64545)", "plan.legend_negative") : C}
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
		this.styles = [u`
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
R([T({ attribute: !1 })], z.prototype, "view", void 0), R([T({ attribute: !1 })], z.prototype, "uiLang", void 0), R([T()], z.prototype, "locale", void 0), R([T()], z.prototype, "timeZone", void 0), R([T({ type: Boolean })], z.prototype, "narrow", void 0), R([T({ attribute: !1 })], z.prototype, "runs", void 0), R([T({ type: Boolean })], z.prototype, "embedded", void 0), R([T({ attribute: !1 })], z.prototype, "opts", void 0), R([T({ attribute: !1 })], z.prototype, "period", void 0), R([E()], z.prototype, "sel", void 0), R([E()], z.prototype, "fcInfo", void 0), z = R([r("zephyr-prices-plan")], z);
// src/set-edit.ts
var B = class extends w {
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
		return F(this.uiLang, e, t);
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
		if (!e) return b``;
		let t = Yt(e, this.uiLang);
		return b`<div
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
		].map((e) => b`<button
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
		].map((e) => b`<button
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
          ${"cycles_before" in e ? b`<label for="se-cycles"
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
                    ${Number.isNaN(this.cyclesValue()) ? b`<p class="cyhelp err" role="alert">
                            ${this.tr("sets.cycles_before_bad")}
                          </p>` : b`<p class="cyhelp muted" id="se-cycles-help">
                            ${this.tr("sets.cycles_before_help")}
                          </p>`}
                  </div>` : C}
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
              ${e.serial ? b`<button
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
                    </button>` : C}
            </dd>
            <dt>${this.tr("sets.ip")}</dt>
            <dd class="mono">${e.host ?? "–"}</dd>
            <dt>${this.tr("sets.power_now")}</dt>
            <dd>
              <b
                >${e.power_w === null ? "–" : tt(e.power_w, this.locale)}</b
              >
              <span class="live"><i></i>${this.tr("sets.live")}</span>
            </dd>
          </dl>
          <p class="muted small">${this.tr("sets.recognise_help")}</p>
        </div>
        ${this.editError ? b`<p class="err" role="alert">${this.editError}</p>` : C}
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
		this.styles = u`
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
R([T({ attribute: !1 })], B.prototype, "set", void 0), R([T({ attribute: !1 })], B.prototype, "uiLang", void 0), R([T()], B.prototype, "locale", void 0), R([T({ attribute: !1 })], B.prototype, "save", void 0), R([T({ attribute: !1 })], B.prototype, "reload", void 0), R([E()], B.prototype, "draftName", void 0), R([E()], B.prototype, "draftPhase", void 0), R([E()], B.prototype, "draftGroup", void 0), R([E()], B.prototype, "draftCycles", void 0), R([E()], B.prototype, "busy", void 0), R([E()], B.prototype, "editError", void 0), R([E()], B.prototype, "copied", void 0), B = R([r("zephyr-set-edit")], B);
// src/sets.ts
function qt(e, t) {
	let n = e.filter((e) => e.online).map((e) => e.power_limits?.[t]?.reported).filter((e) => typeof e == "number");
	return n.length ? n.reduce((e, t) => e + t, 0) : null;
}
function Jt(e, t) {
	if (!e) return !1;
	let n = Date.parse(e);
	return Number.isFinite(n) && t - n < 864e5 && t >= n;
}
function Yt(e, t) {
	return (e.name ?? "").trim() || F(t, "sets.set", { n: e.number });
}
function Xt(e) {
	let t = {};
	for (let n of e?.sets ?? []) {
		let e = (n.name ?? "").trim();
		e && (t[n.number] = e);
	}
	return t;
}
function Zt(e) {
	let t = (e ?? "").trim();
	return t.length >= 4 ? `…${t.slice(-4)}` : null;
}
function Qt(e) {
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
function $t(e) {
	return (e ?? "").replace(/^SolarFlow\s+/i, "").trim() || null;
}
function en(e, t) {
	if (!t.online || t.power_w === null || Math.abs(t.power_w) < 100 || e.state !== 0 || Math.abs(e.power_w) >= 10) return 0;
	let n = t.limits?.min ?? 10, r = t.limits?.max ?? 100;
	return t.power_w < 0 ? e.soc > n + 3 ? -1 : 0 : +(e.soc < r - 3);
}
function tn(e, t, n, r) {
	return e.built_in ? $t(r) ?? F(n, "sets.built_in") : e.model ? t.filter((t) => t.model === e.model).length > 1 ? `${e.model} ${e.number}` : e.model : F(n, "sets.pack", { n: e.index + 1 });
}
function nn(e, t) {
	let n = Math.max(.5, ...e.map((e) => Math.max(e.solar_battery + e.grid_battery, e.battery_house + e.battery_grid))), r = (e) => Math.round(Math.max(e, 0) / n * t * 10) / 10;
	return e.map((e) => ({
		solar: r(e.solar_battery),
		grid: r(e.grid_battery),
		house: r(e.battery_house),
		export: r(e.battery_grid)
	}));
}
function rn(e) {
	return e == null || Number.isNaN(e) ? null : e < 20 ? "low" : e < 50 ? "mid" : "good";
}
function an(e) {
	return e == null || Number.isNaN(e) ? null : e < 5 ? "cold" : e < 45 ? "normal" : e < 50 ? "warm" : "hot";
}
function on(e) {
	return `width:${e}%;background:linear-gradient(90deg,var(--z-soc-low,#e06c6c) 0%,var(--z-soc-low,#e06c6c) 10%,var(--z-soc-mid,#e3c45a) 35%,var(--z-soc-good,#5fb37f) 65%,var(--z-soc-good,#5fb37f) 100%);background-size:${100 / Math.max(e, 1) * 100}% 100%`;
}
var sn = (e) => e <= 30 ? "good" : e <= 100 ? "balancing" : "imbalance";
function cn(e) {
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
				status: sn(t)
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
		status: d === null ? null : sn(d)
	} : null, p = t.some((e) => e.history.some((e) => e.max_mv !== null));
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
		notFull: !i && !p,
		offline: e.filter((e) => !e.online)
	};
}
var V = class extends w {
	constructor(...e) {
		super(...e), this.uiLang = "en", this.locale = "en", this.timeZone = "UTC", this.admin = !1, this.openSet = null, this.limitTip = null, this.editing = null;
	}
	openEdit(e) {
		this.editing = e.id;
	}
	tr(e, t = {}) {
		return F(this.uiLang, e, t);
	}
	num(e, t = 0) {
		return new Intl.NumberFormat(this.locale, {
			minimumFractionDigits: t,
			maximumFractionDigits: t
		}).format(e);
	}
	render() {
		let e = this.view;
		if (!e) return b`<div class="card skeleton" aria-hidden="true"></div>`;
		if (!e.sets.length) return b`<section class="card">
        <p class="text">${this.tr("sets.none")}</p>
      </section>`;
		let t = cn(e.sets), n = e.sets.length > 1, r = n ? e.sets.find((e) => e.id === this.openSet) : void 0, i = e.sets.find((e) => e.id === this.editing);
		return b`
      ${this.renderSummary(t)}
      ${n ? b`${this.renderPhases(e.sets)} ${this.renderTotal(e.sets)}
              <div class="grid">
                ${e.sets.map((e) => this.renderCompact(e))}
              </div>
              ${r ? b`<div class="row">
                      ${this.renderSet(r, e.sets.length)}
                      ${this.renderPacks(r)}
                    </div>` : C}` : e.sets.map((t) => b`<div class="row">
                  ${this.renderSet(t, e.sets.length)} ${this.renderPacks(t)}
                </div>`)}
      ${this.days ? this.renderDays(this.days) : C}
      ${e.sets.length === 1 ? this.renderActivity(e) : C}
      ${i ? b`<zephyr-set-edit
              .set=${i}
              .uiLang=${this.uiLang}
              .locale=${this.locale}
              .save=${this.save}
              .reload=${this.reload}
              @close=${() => this.editing = null}
            ></zephyr-set-edit>` : C}
    `;
	}
	stat(e, t, n = null) {
		return b`<div class="stat">
      <span class="cap">${e}</span
      ><span class="value ${n ? `t-${n}` : ""}">${t}</span>
    </div>`;
	}
	renderSummary(e) {
		let t = e.today, n = t ? `${t.low === t.high ? this.num(t.high) : `${this.num(t.low)}–${this.num(t.high)}`} mV${t.status ? ` · ${this.tr(`sets.cell.${t.status}`)}` : ""}` : "–";
		return b`<section
      class="card summary"
      aria-label=${this.tr("sets.summary")}
    >
      ${this.stat(this.tr("sets.batteries"), this.tr(e.online ? "sets.all_online" : "sets.some_offline", { n: e.packs }))}
      ${this.stat(this.tr("sets.soc_spread"), e.socMin === null ? "–" : e.socMin === e.socMax ? j(e.socMin, this.locale) : `${this.num(e.socMin)}–${j(e.socMax, this.locale)}`, rn(e.socMin))}
      ${this.stat(this.tr("sets.inverter"), e.inverter === null ? "–" : `${this.num(e.inverter)} °C`, an(e.inverter))}
      ${this.stat(this.tr("sets.cell_spread_today"), n)}
      ${this.view?.distributor_rank && (this.view.sets.length ?? 0) > 1 ? this.stat(this.tr("sets.rank"), this.tr("sets.rank_v", {
			deliver: this.view.distributor_rank.deliver.join(", "),
			charge: this.view.distributor_rank.charge.join(", ")
		})) : C}
      ${this.view?.sets.some((e) => e.calibration) ? this.stat(this.tr("sets.cal_stat"), this.tr("sets.cal_stat_v", { until: M(this.view.sets.find((e) => e.calibration).calibration.until, this.locale, this.timeZone) }), "warm") : C}
    </section>`;
	}
	renderName(e, t) {
		let n = Yt(e, this.uiLang), r = this.admin && this.save ? b`<button
            type="button"
            class="pen"
            aria-label=${this.tr("sets.edit_aria", { name: n })}
            @click=${(t) => {
			t.stopPropagation(), this.openEdit(e);
		}}
          >
            ✎
          </button>` : C;
		return t === "h2" ? b`<h2 class="nm">${n} ${r}</h2>` : b`<h3 class="nm">${n} ${r}</h3>`;
	}
	renderId(e) {
		let t = Zt(e.serial);
		return b`${e.model}${t ? ` · ${t}` : ""} ·
    ${this.badge(e.phase ?? null)}`;
	}
	badge(e) {
		let t = e ?? "?";
		return b`<span class="ph ${t === "?" ? "unk" : t}"
      >${t === "?" ? this.tr("sets.phase_unknown") : t}</span
    >`;
	}
	renderLimits(e) {
		let t = e.power_limits;
		if (!t || (this.view?.sets.length ?? 0) < 2) return this.renderBlocked(e);
		let n = this.limitTip === e.id, r = e.limit_previous, i = Jt(e.limit_changed_at, Date.now()) && r, a = (r) => {
			let i = t[r];
			if (i.reported === null) return C;
			let a = i.model !== null && i.reported > 0 && i.reported < i.model;
			return b`<span class=${i.reported === 0 ? "lim zero" : "lim"}
        >${this.tr(`sets.max_${r}`, { w: k(i.reported, this.locale) })}${a ? b` <span class="muted"
                  >${this.tr("sets.model_max", { w: k(i.model, this.locale) })}</span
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
                </button>` : C}</span
      >`;
		};
		return b`<div class="limits">
      ${a("charge")} ${a("deliver")}
      ${n ? b`<p class="more" role="note">
              ${this.tr("sets.limits_lower", { w: k(t.charge.reported ?? t.deliver.reported, this.locale) })}
            </p>` : C}
      ${this.renderBlocked(e)}
      ${i ? b`<span class="muted small"
              >${["charge", "deliver"].filter((e) => r?.[e] != null).map((t) => this.tr(`sets.limit_changed_${t}`, {
			time: M(e.limit_changed_at, this.locale, this.timeZone),
			w: k(r?.[t], this.locale)
		})).join(" · ")}</span
            >` : C}
    </div>`;
	}
	renderBlocked(e) {
		let t = e.power_limits;
		if (!t) return C;
		let n = ["charge", "deliver"].filter((e) => t[e].reported === 0);
		return n.length ? b`${n.map((e) => b`<span class="warnl">${this.tr(`sets.blocked_${e}`)}</span>`)}` : C;
	}
	renderTotal(e) {
		let t = qt(e, "charge"), n = qt(e, "deliver");
		if (t === null && n === null) return C;
		let r = this.fuseGroups ?? [];
		return b`<section class="card phases total">
      <b>${this.tr("sets.together")}</b>
      <span
        >${this.tr("sets.max_charge", { w: t === null ? "–" : k(t, this.locale) })}
        ·
        ${this.tr("sets.max_deliver", { w: n === null ? "–" : k(n, this.locale) })}</span
      >
      ${r.map((e) => b`<span class="fuse">${this.fuseText(e)}</span>`)}
    </section>`;
	}
	fuseText(e) {
		let [t, n] = e.name.split(":"), r = t === "group" ? this.tr("sets.fuse_group", { group: n }) : t === "phase" && n && n !== "?" ? this.tr("sets.fuse_phase", { phase: n }) : t === "phase" ? this.tr("sets.fuse_unknown") : this.tr("sets.fuse_all");
		return this.tr(e.default ? "sets.fuse_capped_default" : "sets.fuse_capped", {
			w: k(e.cap_w, this.locale),
			a: e.fuse_a,
			where: r,
			sets: e.sets.map((e) => {
				let t = this.view?.sets.find((t) => t.number === e);
				return t ? Yt(t, this.uiLang) : String(e);
			}).join(" + ")
		});
	}
	renderPhases(e) {
		let t = Qt(e), n = t.some((e) => e.phase === "?");
		return b`<section
      class="card phases"
      aria-label=${this.tr("sets.phases")}
    >
      <b>${this.tr("sets.phases")}</b>
      ${t.map((e) => b`<span class="pg"
            >${this.badge(e.phase === "?" ? "?" : e.phase)}
            ${e.sets.map((e) => Yt(e, this.uiLang)).join(", ")}</span
          >`)}
      ${n ? b`<span class="warn">${this.tr("sets.phase_unknown_note")}</span>` : C}
    </section>`;
	}
	renderCompact(e) {
		let t = e.online ? e.calibration ? "calibrating" : e.status ?? "standby" : "offline", n = this.openSet === e.id, r = () => this.openSet = n ? null : e.id;
		return b`<article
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
        <span class="csoc t-${rn(e.soc) ?? "none"}"
          >${e.soc === null ? "–" : j(e.soc, this.locale)}</span
        >
        <span class="muted"
          >${e.power_w === null ? "–" : tt(e.power_w, this.locale)}</span
        >
        ${this.renderAsked(e)}
        <span class="muted cmeta"
          >${this.tr(e.packs.length === 1 ? "sets.packs_1" : "sets.packs_n", { n: e.packs.length })}${e.capacity_kwh ? ` · ${A(e.capacity_kwh, this.locale)}` : ""}${e.enclosure_temp === null ? "" : ` · ${this.num(e.enclosure_temp)} °C`}</span
        >
      </div>
      <div class="bar thin" aria-hidden="true">
        <div class="fill" style=${on(e.soc ?? 0)}></div>
      </div>
      ${this.renderCalibration(e, !0)} ${this.renderBlocked(e)}
      ${this.renderDistBlocked(e)}
      ${e.distributor?.learned_start_s ? b`<p class="cstart muted">
              ${this.tr("sets.start_time")}:
              ${this.tr("sets.start_time_v", {
			cold: this.num(Math.round(e.distributor.learned_start_s.cold_s ?? 0)),
			awake: this.num(Math.round(e.distributor.learned_start_s.awake_s ?? 0))
		})}
            </p>` : C}
    </article>`;
	}
	renderAsked(e, t = !1) {
		let n = e.distributor;
		if (!n) return C;
		let r = n.setpoint === null || n.setpoint === void 0 ? "–" : tt(n.setpoint, this.locale);
		return b`<span class="asked"
      ><i
        class=${n.active ? "dot on" : "dot"}
        title=${this.tr(n.active ? "sets.dist_active" : "sets.dist_rest")}
      ></i
      >${n.setpoint === null || n.setpoint === void 0 ? "" : `${t ? r : this.tr("sets.asked", { w: r })} · `}${this.tr(n.active ? "sets.dist_active" : "sets.dist_rest")}</span
    >`;
	}
	renderDistBlocked(e) {
		let t = e.distributor?.blocked_s ?? 0;
		return t <= 0 ? C : b`<p class="distnote" role="status">
      ${this.tr("sets.dist_blocked", { min: Math.max(1, Math.round(t / 60)) })}
    </p>`;
	}
	renderSet(e, t) {
		let n = e.soc ?? 0, r = e.online ? e.calibration ? "calibrating" : e.status ?? "standby" : "offline", i = (e, t, n = null) => b`<div>
        <dt>${e}</dt>
        <dd class=${n ? `t-${n}` : ""}>${t}</dd>
      </div>`, a = e.last_full ? P(e.last_full, Date.now(), this.timeZone) ? `${this.tr("sets.today")} ${M(e.last_full, this.locale, this.timeZone)}` : N(e.last_full, this.locale, this.timeZone) : this.tr("sets.unknown");
		return b`<article class="card set">
      <div class="head">
        <div>
          ${this.renderName(e, "h2")}
          <span class="muted idl"
            >${this.badge(e.phase ?? null)}${e.packs.length ? ` · ${this.tr(e.packs.length === 1 ? "sets.packs_1" : "sets.packs_n", { n: e.packs.length })}` : ""}${e.capacity_kwh ? ` · ${A(e.capacity_kwh, this.locale)}` : ""}</span
          >
        </div>
        <span class="heads"
          >${this.renderPref(e)}<span class="chip ${r}"
            >${this.tr(`sets.status.${r}`)}</span
          ></span
        >
      </div>
      ${this.renderLimits(e)}
      ${e.soc === null ? b`<p class="text">${this.tr("battery.unknown")}</p>` : b`<div class="big-row">
                <span class="big t-${rn(n)}"
                  >${j(n, this.locale)}</span
                >
                ${e.energy_kwh !== null && e.capacity_kwh ? b`<span class="muted"
                        >${this.tr("battery.of", {
			energy: A(e.energy_kwh, this.locale),
			capacity: A(e.capacity_kwh, this.locale)
		})}</span
                      >` : C}
              </div>
              <div
                class="bar"
                role="meter"
                aria-valuemin="0"
                aria-valuemax="100"
                aria-valuenow=${Math.round(n)}
                aria-label=${this.tr("battery.title")}
              >
                <div class="fill" style=${on(n)}></div>
                ${e.limits?.min == null ? C : b`<div class="mark" style="left:${e.limits.min}%"></div>`}
                ${e.limits?.max == null ? C : b`<div class="mark" style="left:${e.limits.max}%"></div>`}
              </div>`}
      ${this.renderCalibration(e)}
      <dl>
        ${i(this.tr("sets.power"), e.power_w === null ? "–" : tt(e.power_w, this.locale))}
        ${e.distributor ? b`<div>
                <dt>${this.tr("sets.asked_label")}</dt>
                <dd>${this.renderAsked(e, !0)}</dd>
              </div>` : C}
        ${e.solar_w ? i(this.tr("sets.solar"), tt(e.solar_w, this.locale).replace("+", "")) : C}
        ${i(this.tr("sets.inverter"), e.enclosure_temp === null ? "–" : `${this.num(e.enclosure_temp)} °C`, an(e.enclosure_temp))}
        ${i(this.tr("sets.last_full"), a)}
        <div
          title=${e.relays_commanded_24h == null ? C : this.tr("sets.switches_tip", { n: e.relays_commanded_24h })}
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
		})) : C}
      </dl>
      ${this.renderShortfall(e)} ${this.renderOffgrid(e)}
      ${this.renderDistBlocked(e)}
      <div class="foot">
        <span>${t >= 6 ? this.tr("sets.max_sets") : ""}</span>
        ${t < 6 ? b`<a class="button" href="/config/integrations/integration/zephyr">${this.tr("sets.add")}</a>` : C}
      </div>
    </article>`;
	}
	renderOffgrid(e) {
		let t = e.offgrid;
		if (!t) return C;
		let n = !!t.pending || !!t.shadow || !e.online, r = t.pending ?? t.mode, i = !t.pending && t.mode !== "off" && (t.power_w ?? 0) > 5, a = t.pending ? this.tr("sets.og.waiting") : t.mode === "off" ? this.tr("sets.og.off_now") : t.power_w === null ? "–" : this.tr("sets.og.power_now", { w: tt(t.power_w, this.locale).replace("+", "") }), o = (t) => b`<button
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
		return b`<div class="og">
      <div class="og-row">
        <div>
          <div class="og-title">${this.tr("sets.og.title")}</div>
          <div class="muted og-sub">
            ${t.mode === "eco" && !t.pending ? `${this.tr("sets.og.eco")} · ` : ""}${a}
          </div>
        </div>
        ${this.admin ? b`<div
                class="seg"
                role="group"
                aria-label=${this.tr("sets.og.title")}
              >
                ${o("on")}${o("off")}
              </div>` : b`<span class="chip">${this.tr(`sets.og.${t.mode}`)}</span>`}
      </div>
      ${t.failed_at && !t.pending ? b`<p class="og-note og-warn">
              ${this.tr("sets.og.failed", { state: this.tr(`sets.og.${t.mode}`).toLowerCase() })}
            </p>` : C}
      ${t.shadow ? b`<p class="og-note muted">${this.tr("sets.og.shadow")}</p>` : i ? b`<p class="og-note muted">${this.tr("sets.og.awake")}</p>` : C}
    </div>`;
	}
	renderShortfall(e) {
		let t = e.shortfall;
		if (!t) return C;
		let n = (e) => e === null ? "–" : (e / 1e3).toLocaleString(this.locale, {
			minimumFractionDigits: 1,
			maximumFractionDigits: 1
		}), r = (e) => [e.inv_temp_max_c === null ? "" : this.tr("sets.sf.inv", { c: this.num(Math.round(e.inv_temp_max_c)) }), e.pack_temp_max_c === null ? "" : this.tr("sets.sf.pack", { c: this.num(Math.round(e.pack_temp_max_c)) })].filter(Boolean).join(", "), i = (e) => e.cause === "heat" ? this.tr("sets.sf.cause_heat", { temps: r(e) }) : this.tr(`sets.sf.cause_${e.cause}`), a = t.active;
		if (a) {
			let t = e.power_w === null ? a.mean_w : Math.abs(e.power_w);
			return b`<div class="sf">
        <div class="sf-title">
          ${this.tr(`sets.sf.now_${a.direction}`, {
				w: n(t),
				limit: n(a.cause === "stuck" && a.asked_w ? a.asked_w : a.limit_w),
				since: M(a.start, this.locale, this.timeZone)
			})}
        </div>
        <div>${i(a)}</div>
        <div class="muted">
          ${this.tr(a.cause === "heat" ? "sets.sf.holds_heat" : "sets.sf.holds")}
        </div>
      </div>`;
		}
		let o = t.periods.at(-1);
		return !t.shortfall_24h || !o ? C : b`<p class="sf-past muted">
      ${this.tr(t.shortfall_24h === 1 ? "sets.sf.past_1" : "sets.sf.past_n", { n: t.shortfall_24h })}
      ${this.tr("sets.sf.last", {
			from: M(o.start, this.locale, this.timeZone),
			until: o.end ? M(o.end, this.locale, this.timeZone) : "…",
			mean: n(o.mean_w),
			limit: n(o.limit_w),
			cause: this.tr(`sets.sf.short_${o.cause}`)
		})}
    </p>`;
	}
	renderPref(e) {
		return !this.view?.sets.some((e) => e.preferred) || this.view.sets.length < 2 ? C : e.preferred ? b`<span class="pref on" title=${this.tr("sets.pref_title")}
          >★ ${this.tr("sets.pref_first")}</span
        >` : b`<span class="pref">${this.tr("sets.pref_after")}</span>`;
	}
	renderCalibration(e, t = !1) {
		let n = e.calibration;
		if (!n) return C;
		let r = Date.parse(n.since), i = Date.parse(n.until), a = i > r ? Math.min(1, Math.max(0, (Date.now() - r) / (i - r))) : 0, o = (e) => M(e, this.locale, this.timeZone);
		return t ? b`<p class="cal small">
        ${this.tr("sets.cal_short", { until: o(n.until) })}
      </p>` : b`<div class="cal" role="status">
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
		return e.packs.length ? b`<section
      class="card packs"
      aria-label=${this.tr("sets.in_set")}
    >
      <div class="head">
        <h2>${this.tr("sets.in_set")}</h2>
        <span class="muted">${this.tr("sets.pack_power_note")}</span>
      </div>
      ${e.calibration ? b`<p class="muted calpacks">
              ${this.tr("sets.calibrating_packs")}
            </p>` : C}
      <div class="grid">
        ${e.packs.map((t) => {
			let n = t.cell_status, r = en(t, e);
			return b`<div class="pack ${e.online ? "" : "off"}">
            <div class="ph">
              <strong>${tn(t, e.packs, this.uiLang, e.model)}</strong
              ><span class="muted"
                >${t.capacity_kwh ? A(t.capacity_kwh, this.locale, 2) : this.tr("sets.unknown_type")}</span
              >
            </div>
            <div class="big-row">
              <span class="mid t-${rn(t.soc)}"
                >${j(t.soc, this.locale)}</span
              >
              ${t.energy_kwh === null ? C : b`<span class="muted">${A(t.energy_kwh, this.locale, 2)}</span>`}
            </div>
            <div class="bar thin">
              <div class="fill" style=${on(t.soc)}></div>
            </div>
            <dl>
              <div>
                <dt>${this.tr("sets.power")}</dt>
                <dd>
                  ${tt(t.power_w, this.locale)}
                  ${r ? b`<span
                          class="tag imbalance"
                          title=${this.tr(r < 0 ? "sets.pack_idle_deliver" : "sets.pack_idle_charge")}
                          >${this.tr("sets.pack_idle")}</span
                        >` : C}
                </dd>
              </div>
              <div>
                <dt>${this.tr("sets.temp")}</dt>
                <dd class="t-${an(t.temp) ?? "none"}">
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
                  ${n ? b`<span class="tag ${n}"
                          >${this.tr(`sets.cell.${n}`)}</span
                        >` : t.cell_delta_mv === null ? C : b`<span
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
    </section>` : b``;
	}
	renderDays(e) {
		let t = nn(e.days, 80), n = (e) => this.num(e, 1), r = e.days[e.days.length - 1]?.date, i = (t, n, r) => b`<div class="tr" role="row">
        <span role="rowheader" class="rh"
          >${t}${n ? b`<small>${n}</small>` : C}</span
        >
        ${e.days.map((e) => {
			let t = e.quarters ? r(e) : "–";
			return b`<span
            role="cell"
            class="cell val ${t === "–" ? "empty" : ""}"
            >${t}</span
          >`;
		})}
      </div>`, a = e.week, o = e.days[0]?.date, s = (e) => N(`${e}T12:00:00Z`, this.locale, this.timeZone), c = [
			this.tr("sets.days_week_charged", {
				kwh: n(a.charged),
				solar: n(a.solar_battery),
				grid: n(a.grid_battery)
			}),
			this.tr("sets.days_week_delivered", { kwh: n(a.delivered) }),
			a.cycles === null ? null : this.tr("sets.days_week_cycles", { n: this.num(a.cycles, 1) }),
			a.efficiency === null ? null : this.tr("sets.days_week_efficiency", { pct: j(a.efficiency * 100, this.locale) }) + (a.efficiency_days && a.efficiency_days < 7 ? ` (${this.tr("sets.days_n", { n: a.efficiency_days })})` : ""),
			a.grid_price === null ? null : this.tr("sets.days_week_price", { price: O(a.grid_price, this.locale) })
		].filter((e) => e !== null);
		return b`<section class="card" aria-label=${this.tr("sets.days_title")}>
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
          ${e.days.map((e) => b`<span role="columnheader" class="dh ${e.date === r ? "today" : ""}">${s(e.date)}</span>`)}
        </div>
        <div class="tr bars" aria-hidden="true">
          <span class="rh axis"
            ><small>${this.tr("sets.days_up")}</small
            ><small>${this.tr("sets.days_down")}</small></span
          >
          ${t.map((t, n) => b`<div class="daybar" style="--half:${80}px">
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
        ${i(this.tr("sets.days_soc"), this.tr("sets.days_soc_sub"), (e) => e.soc_min === null || e.soc_max === null ? "–" : `${this.num(e.soc_min)}–${j(e.soc_max, this.locale)}`)}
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
		return b`<section
      class="card"
      aria-label=${this.tr("sets.activity_title")}
    >
      <div class="head">
        <h2>${this.tr("sets.activity_title")}</h2>
        <div class="legend">
          <span
            ><i style="background:${L("charge")}"></i
            >${this.tr("action.charge")}</span
          >
          <span
            ><i style="background:${L("deliver")}"></i
            >${this.tr("action.deliver")}</span
          >
          <span
            ><i style="background:${L("hold")}"></i
            >${this.tr("action.hold")}</span
          >
        </div>
      </div>
      <div class="activity" aria-hidden="true">
        ${e.activity_24h.map((e) => {
			e.action in i && (i[e.action] += 1);
			let t = r(e.start);
			return b`<div
            title="${M(e.start, this.locale, this.timeZone)}–${M(e.end, this.locale, this.timeZone)} · ${this.tr(`action.${e.action}`)}"
            style="left:${t}%;width:${r(e.end) - t}%;background:${L(e.action)}"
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
		].map((e) => b`<span>${M(new Date(n + e * 36e5).toISOString(), this.locale, this.timeZone)}</span>`)}
        <span>${this.tr("plan.now_short")}</span>
      </div>
      ${e.activity_24h.length ? C : b`<p class="text small">${this.tr("sets.no_activity")}</p>`}
    </section>`;
	}
	static {
		this.styles = u`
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
R([T({ attribute: !1 })], V.prototype, "days", void 0), R([T({ attribute: !1 })], V.prototype, "view", void 0), R([T({ attribute: !1 })], V.prototype, "fuseGroups", void 0), R([T({ attribute: !1 })], V.prototype, "uiLang", void 0), R([T()], V.prototype, "locale", void 0), R([T()], V.prototype, "timeZone", void 0), R([T({ type: Boolean })], V.prototype, "admin", void 0), R([T({ attribute: !1 })], V.prototype, "save", void 0), R([T({ attribute: !1 })], V.prototype, "setOffgrid", void 0), R([T({ attribute: !1 })], V.prototype, "reload", void 0), R([E()], V.prototype, "openSet", void 0), R([E()], V.prototype, "limitTip", void 0), R([E()], V.prototype, "editing", void 0), V = R([r("zephyr-sets")], V);
// src/curtail-inverters.ts
var ln = [
	"limit",
	"switch",
	"export_limit"
];
function un(e) {
	return e.map((e) => ({
		id: e.id,
		name: e.name ?? "",
		kind: e.kind,
		entity: e.entity ?? "",
		rated: e.rated_w ? String(Math.round(e.rated_w)) : ""
	}));
}
function dn() {
	return {
		id: "",
		name: "",
		kind: "limit",
		entity: "",
		rated: ""
	};
}
function fn(e) {
	let t = Number(e.rated.replace(",", "."));
	return e.rated.trim() && Number.isFinite(t) && t > 0 ? t : null;
}
function pn(e) {
	let t = -1;
	return e.forEach((n, r) => {
		let i = fn(n);
		n.kind === "limit" && i !== null && (t < 0 || i > (fn(e[t]) ?? 0)) && (t = r);
	}), e.map((e, n) => e.kind === "export_limit" ? "export_limit" : n === t ? "regulator" : "unit");
}
function mn(e, t) {
	return JSON.stringify(e) !== JSON.stringify(t);
}
function hn(e) {
	let t = {};
	return e.forEach((e, n) => {
		let r = e.kind === "limit" ? "number" : "switch";
		e.entity ? e.entity.startsWith(`${r}.`) || (t[`${n}.entity`] = `not_${r}`) : t[`${n}.entity`] = "required", e.rated.trim() && fn(e) === null ? t[`${n}.rated_w`] = "bad_number" : e.kind === "limit" && fn(e) === null && (t[`${n}.rated_w`] = "required");
	}), t;
}
function gn(e) {
	return e.map((e) => ({
		...e.id ? { id: e.id } : {},
		name: e.name.trim(),
		kind: e.kind,
		entity: e.entity,
		rated_w: e.kind === "export_limit" ? null : fn(e)
	}));
}
var _n = [
	"morning",
	"afternoon",
	"evening",
	"night"
], vn = [
	"dishwasher",
	"washer",
	"dryer_heat_pump",
	"dryer_condenser"
];
function yn(e) {
	return e.filter((e) => vn.includes(e.kind));
}
function bn(e, t) {
	return e.planned.filter((e) => e.appliance === t).sort((e, t) => (e.best_start ?? "9999").localeCompare(t.best_start ?? "9999") || e.index - t.index);
}
function xn(e, t) {
	return t >= (e === "washer" ? 2 : 1) ? "clear" : "plan";
}
var Sn = (e) => {
	let [t, n] = e.split(":").map(Number);
	return t * 60 + n;
};
function Cn(e, t, n, r) {
	let i = $e("en-GB", {
		timeZone: r,
		hour: "2-digit",
		minute: "2-digit",
		hourCycle: "h23"
	}), a = Math.max(1, t.minutes), o = t.profile_w && t.profile_w.length ? t.profile_w.map((e) => e / 6e4) : Array(a).fill(t.kwh / a), s = o.length, c = /* @__PURE__ */ new Map();
	for (let t of e) t.buy !== null && c.set(new Date(t.start).getTime(), t.buy);
	let l = t.window.from ? Sn(t.window.from) : null, u = Sn(t.window.until), d = (e) => l === null ? !0 : l <= u ? e >= l && e <= u : e >= l || e <= u, f = null;
	for (let t of e) {
		let e = new Date(t.start).getTime();
		if (e + 9e5 <= n || t.buy === null || l === null && e - n > 864e5) continue;
		let r = Sn(i.format(new Date(e)));
		if (!d(r) || !d((r + s) % 1440)) continue;
		let a = 0, u = !0;
		for (let t = 0; t < s; t++) {
			let n = e + t * 6e4, r = c.get(n - n % 9e5);
			if (r === void 0) {
				u = !1;
				break;
			}
			a += o[t] * r;
		}
		u && (f === null || a < f) && (f = a);
	}
	return f;
}
var H = class extends w {
	constructor(...e) {
		super(...e), this.quarters = [], this.uiLang = "en", this.locale = "en", this.timeZone = "UTC", this.clockMs = Date.now(), this.busy = null;
	}
	tr(e, t = {}) {
		return F(this.uiLang, e, t);
	}
	when(e) {
		let t = P(e, this.clockMs, this.timeZone);
		return `${this.tr(t ? "appl.today" : "appl.tomorrow")} ${M(e, this.locale, this.timeZone)}`;
	}
	async tap(e, t) {
		if (!this.busy) {
			this.busy = e.id;
			try {
				xn(e.kind, t) === "clear" ? await this.clear?.(e.id) : await this.plan?.(e.id, {});
			} finally {
				this.busy = null;
			}
		}
	}
	render() {
		let e = this.view, t = e ? yn(e.appliances) : [];
		return !e || !t.length ? C : b`<div
      class="row"
      role="group"
      aria-label=${this.tr("appl.title")}
    >
      ${t.map((t) => this.button(t, bn(e, t.id)))}
    </div>`;
	}
	button(e, t) {
		let n = t.length > 0, r = t.map((e) => e.fixed_start ?? e.best_start).filter((e) => !!e), i = t.reduce((e, t) => e + (t.cost ?? 0), 0), a = t.reduce((e, t) => e + (t.saving ?? 0), 0), o = t.find((e) => e.after)?.after ?? null, s, c = null;
		if (!n) {
			let t = Cn(this.quarters, e, this.clockMs, this.timeZone);
			s = t === null ? this.tr("appl.tap") : this.tr("appl.per_run", { euro: O(t, this.locale) });
		} else if (!r.length) s = this.tr("appl.calculating");
		else {
			let e = r.map((e, t) => t === 0 ? this.when(e) : M(e, this.locale, this.timeZone));
			s = `${this.tr("appl.start")} ${e.join(` ${this.tr("appl.and")} `)} · ${O(i, this.locale)}`, c = o ? this.tr("appl.after_wash") : a >= .01 ? this.tr("appl.cheaper", { euro: O(a, this.locale) }) : null;
		}
		let l = n ? `${e.name} ${t.length}×` : e.name, u = xn(e.kind, t.length) === "clear" ? "appl.tap_clear" : n ? "appl.tap_more" : "appl.tap_plan";
		return b`<button
      type="button"
      class=${`b${n ? " on" : ""}`}
      aria-pressed=${n ? "true" : "false"}
      ?disabled=${this.busy === e.id}
      title=${this.tr(u)}
      @click=${() => void this.tap(e, t.length)}
    >
      <b
        >${l}${e.running ? b`<span class="dot" title=${this.tr("appl.running")}></span>` : C}</b
      >
      <span>${s}</span>
      ${c ? b`<em class=${o ? "muted" : ""}>${c}</em>` : C}
    </button>`;
	}
	static {
		this.styles = u`
    :host {
      display: block;
    }
    .row {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      margin-top: 14px;
    }
    .b {
      display: flex;
      flex-direction: column;
      align-items: flex-start;
      gap: 1px;
      min-width: 150px;
      padding: 9px 16px;
      border-radius: 14px;
      border: 1px solid var(--z-border);
      background: var(--z-card);
      color: var(--z-text);
      font: inherit;
      text-align: left;
      cursor: pointer;
    }
    .b:disabled {
      opacity: 0.6;
      cursor: progress;
    }
    .b b {
      font-size: 15px;
      display: flex;
      align-items: center;
      gap: 6px;
    }
    .b span {
      font-size: 12.5px;
      color: var(--z-muted);
    }
    .b em {
      font-style: normal;
      font-size: 12px;
      font-weight: 600;
      color: var(--z-good-text);
    }
    .b em.muted {
      color: var(--z-muted);
    }
    .b.on {
      background: color-mix(in srgb, var(--z-charge) 10%, var(--z-card));
      border-color: color-mix(in srgb, var(--z-charge) 50%, var(--z-card));
    }
    .b.on b {
      color: var(--z-charge);
    }
    .b.on span {
      color: var(--z-text);
    }
    .dot {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: var(--z-charge);
      display: inline-block;
      animation: pulse 1.6s ease-in-out infinite;
    }
    @keyframes pulse {
      50% {
        opacity: 0.3;
      }
    }
    @media (max-width: 600px) {
      .b {
        min-width: 0;
        flex: 1 1 100%;
      }
    }
  `;
	}
};
R([T({ attribute: !1 })], H.prototype, "view", void 0), R([T({ attribute: !1 })], H.prototype, "quarters", void 0), R([T({ attribute: !1 })], H.prototype, "uiLang", void 0), R([T()], H.prototype, "locale", void 0), R([T()], H.prototype, "timeZone", void 0), R([T({ type: Number })], H.prototype, "clockMs", void 0), R([T({ attribute: !1 })], H.prototype, "plan", void 0), R([T({ attribute: !1 })], H.prototype, "clear", void 0), R([E()], H.prototype, "busy", void 0), H = R([r("zephyr-appliances")], H);
function wn(e) {
	return e.startsWith("dryer") ? "dryer" : ["washer", "dishwasher"].includes(e) ? e : "other";
}
// node_modules/lit-html/directive.js
var Tn = {
	ATTRIBUTE: 1,
	CHILD: 2,
	PROPERTY: 3,
	BOOLEAN_ATTRIBUTE: 4,
	EVENT: 5,
	ELEMENT: 6
}, En = (e) => (...t) => ({
	_$litDirective$: e,
	values: t
}), Dn = class {
	constructor(e) {}
	get _$AU() {
		return this._$AM._$AU;
	}
	_$AT(e, t, n) {
		this._$Ct = e, this._$AM = t, this._$Ci = n;
	}
	_$AS(e, t) {
		return this.update(e, t);
	}
	update(e, t) {
		return this.render(...t);
	}
}, On = class extends Dn {
	constructor(e) {
		if (super(e), this.it = C, e.type !== Tn.CHILD) throw Error(this.constructor.directiveName + "() can only be used in child bindings");
	}
	render(e) {
		if (e === C || e == null) return this._t = void 0, this.it = e;
		if (e === S) return e;
		if (typeof e != "string") throw Error(this.constructor.directiveName + "() called with a non-string value");
		if (e === this.it) return this._t;
		this.it = e;
		let t = [e];
		return t.raw = t, this._t = {
			_$litType$: this.constructor.resultType,
			strings: t,
			values: []
		};
	}
};
On.directiveName = "unsafeHTML", On.resultType = 1;
// node_modules/lit-html/directives/unsafe-svg.js
var kn = class extends On {};
kn.directiveName = "unsafeSVG", kn.resultType = 2;
var An = En(kn);
// src/flow.ts
function jn(e, t, n, r = 0) {
	let i = Math.max(0, e ?? 0), a = t ?? 0, o = n ?? 0, s = Math.max(0, a + i - o), c = Math.max(0, o), l = Math.max(0, -o), u = Math.min(i, s), d = Math.min(i - u, c), f = Math.max(0, i - u - d), p = Math.min(l, s - u), m = Math.max(0, l - p), h = Math.max(0, s - u - p), g = Math.max(0, c - d);
	return {
		solar: i,
		grid: a,
		battery: o,
		house: s,
		airco: Math.min(Math.max(0, r), s),
		paths: {
			solar_house: u,
			solar_battery: d,
			solar_grid: f,
			grid_house: h,
			grid_battery: g,
			battery_house: p,
			battery_grid: m
		}
	};
}
var Mn = {
	solar: [320, 92],
	grid: [104, 250],
	house: [536, 250],
	battery: [320, 408]
}, U = [320, 250], Nn = 50;
function Pn(e, t) {
	let [n, r] = Mn[e], [i, a] = Mn[t], o = (e, t, n, r) => {
		let i = Math.hypot(n - e, r - t) || 1;
		return [e + (n - e) / i * 56, t + (r - t) / i * 56];
	}, [s, c] = o(n, r, U[0], U[1]), [l, u] = o(i, a, U[0], U[1]);
	return `M${s.toFixed(1)},${c.toFixed(1)} Q${U[0]},${U[1]} ${l.toFixed(1)},${u.toFixed(1)}`;
}
var Fn = {
	solar: "M12 7a5 5 0 1 0 0 10 5 5 0 0 0 0-10zm0-5v2.5m0 15V22M2 12h2.5m15 0H22M4.9 4.9l1.8 1.8m10.6 10.6 1.8 1.8M4.9 19.1l1.8-1.8m10.6-10.6 1.8-1.8",
	grid: "M9 2 6 22m9-20 3 20M5.5 8h13M4.5 14h15M12 2v20",
	house: "M3.5 11.5 12 4.5l8.5 7M6 10v9.5h12V10M10 19.5v-5h4v5",
	battery: "M8 5.5h8a1.5 1.5 0 0 1 1.5 1.5v12.5A1.5 1.5 0 0 1 16 21H8a1.5 1.5 0 0 1-1.5-1.5V7A1.5 1.5 0 0 1 8 5.5zM10 3h4"
}, In = class extends w {
	constructor(...e) {
		super(...e), this.uiLang = "en", this.locale = "en", this.narrow = !1, this.onMedia = () => this.narrow = !!this.media?.matches;
	}
	connectedCallback() {
		super.connectedCallback(), this.media = window.matchMedia("(max-width: 600px)"), this.media.addEventListener("change", this.onMedia), this.onMedia();
	}
	disconnectedCallback() {
		this.media?.removeEventListener("change", this.onMedia), super.disconnectedCallback();
	}
	tr(e, t = {}) {
		return F(this.uiLang, e, t);
	}
	render() {
		let e = this.now;
		if (!e) return b`<div class="skeleton"></div>`;
		let t = e.excluded?.active ? e.excluded.power_w ?? 0 : 0, n = jn(e.solar_w, e.grid_w, e.battery_w, t), r = n.paths, i = Math.max(500, ...Object.values(r)), a = (e, t, n, a) => {
			let o = r[e], s = Pn(t, n);
			if (o < 10) return x`<path d=${s} class="track"></path>`;
			let c = Math.min(1, o / i), l = 2 + Math.round(c * 3), u = (3.2 - c * 1.8).toFixed(2);
			return x`<path d=${s} class="track lit ${a}" style=${`stroke-width:${2 + c * 3}`}></path>
        ${Array.from({ length: l }, (e, t) => x`<circle r=${3 + c * 2.5} class=${`dot ${a}`}>
          <animateMotion dur=${`${u}s`} repeatCount="indefinite" begin=${`-${(t * Number(u) / l).toFixed(2)}s`} path=${s}></animateMotion>
        </circle>`)}`;
		}, o = e.soc, s = 2 * Math.PI * 46;
		return b`<section class="card" aria-labelledby="fl-title">
      <div class="head">
        <h2 id="fl-title">${this.tr("flow.title")}</h2>
        ${e.live ? C : b`<span class="chip">${this.tr("flow.shadow_chip")}</span>`}
      </div>
      <svg
        viewBox=${this.narrow ? "0 0 640 620" : "0 0 640 540"}
        class=${this.narrow ? "stage narrow" : "stage"}
        role="img"
        aria-label=${this.summary(n)}
      >
        <defs>
          <radialGradient id="glow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" class="glow0"></stop>
            <stop offset="100%" class="glow1"></stop>
          </radialGradient>
        </defs>
        <circle cx=${U[0]} cy=${U[1]} r="150" fill="url(#glow)"></circle>
        ${a("solar_house", "solar", "house", "sun")}
        ${a("solar_battery", "solar", "battery", "sun")}
        ${a("solar_grid", "solar", "grid", "sun")}
        ${a("grid_house", "grid", "house", "grid")}
        ${a("grid_battery", "grid", "battery", "grid")}
        ${a("battery_house", "battery", "house", "bat")}
        ${a("battery_grid", "battery", "grid", "bat")}
        <circle cx=${U[0]} cy=${U[1]} r="5" class="hub"></circle>
        ${this.node("solar", this.tr("flow.solar"), k(n.solar, this.locale), e.curtail?.active && e.curtail.percent !== null ? this.tr("flow.curtailed", { pct: e.curtail.percent }) : e.curtail?.active && e.curtail.switch_on ? this.tr("flow.inverter_off") : n.solar < 10 ? this.tr("flow.none") : e.solar_estimated ? this.tr("flow.estimated") : "", n.solar >= 10)}
        ${this.node("grid", this.tr(Math.abs(n.grid) < 30 ? "flow.grid" : n.grid > 0 ? "flow.grid_in" : "flow.grid_out"), k(Math.abs(n.grid), this.locale), Math.abs(n.grid) < 30 ? this.tr("flow.balanced") : "", Math.abs(n.grid) >= 30)}
        ${this.node("house", this.tr("flow.house"), k(n.house, this.locale), n.airco >= 10 ? this.tr("flow.airco", { w: k(n.airco, this.locale) }) : "", !0)}
        ${this.node("battery", this.tr(n.battery > 10 ? "flow.charging" : n.battery < -10 ? "flow.delivering" : "flow.battery"), k(Math.abs(n.battery), this.locale), e.curtail?.export_blocked ? `${o === null ? "" : `${j(o, this.locale)} · `}${this.tr("flow.export_blocked")}` : o === null ? "" : j(o, this.locale), Math.abs(n.battery) > 10)}
        ${o === null ? C : x`<circle cx=${Mn.battery[0]} cy=${Mn.battery[1]} r=${46} class="socring"
              stroke-dasharray=${`${s * Math.max(0, Math.min(100, o)) / 100} ${s}`}
              transform=${`rotate(-90 ${Mn.battery[0]} ${Mn.battery[1]})`}></circle>`}
      </svg>
      <p class="sum">${this.summary(n)}</p>
    </section>`;
	}
	summary(e) {
		let t = [], n = e.paths, r = (e) => k(e, this.locale);
		if (n.solar_house >= 10 && t.push(this.tr("flow.s_solar_house", { w: r(n.solar_house) })), n.battery_house >= 10 && t.push(this.tr("flow.s_battery_house", { w: r(n.battery_house) })), n.grid_house >= 10 && t.push(this.tr("flow.s_grid_house", { w: r(n.grid_house) })), n.solar_battery >= 10 && t.push(this.tr("flow.s_solar_battery", { w: r(n.solar_battery) })), n.grid_battery >= 10 && t.push(this.tr("flow.s_grid_battery", { w: r(n.grid_battery) })), n.solar_grid + n.battery_grid >= 10 && t.push(this.tr("flow.s_export", { w: r(n.solar_grid + n.battery_grid) })), !t.length) return this.tr("flow.s_idle");
		let i = t.join("; ");
		return `${i.charAt(0).toUpperCase()}${i.slice(1)}.`;
	}
	node(e, t, n, r, i) {
		let [a, o] = Mn[e], s = this.narrow ? 1.7 : 1, c = e === "solar" && this.narrow, l = c ? a + Nn + 16 : a, u = c ? o - 30 : e === "solar" ? o - Nn - 44 : o + Nn + 26 * s, d = c ? "start" : "middle";
		return x`<g class=${`node ${e}${i ? " active" : ""}`} text-anchor=${d}>
      <circle cx=${a} cy=${o} r=${58} class="halo"></circle>
      <circle cx=${a} cy=${o} r=${Nn} class="disc"></circle>
      <circle cx=${a} cy=${o} r=${46} class="ring"></circle>
      <g transform=${`translate(${a - 22} ${o - 22}) scale(1.833)`}><path d=${Fn[e]} class="icon"></path></g>
      <text x=${l} y=${u} class="label" text-anchor=${d}>${t.toUpperCase()}</text>
      <text x=${l} y=${u + 26 * s} class="value" text-anchor=${d}>${n}</text>
      ${r ? x`<text x=${l} y=${u + 44 * s} class="sub" text-anchor=${d}>${r}</text>` : C}
    </g>`;
	}
	static {
		this.styles = u`
    :host {
      display: block;
      color: var(--z-text);
      font-family: var(--z-font);
    }
    .card {
      background: var(--z-card);
      border: 1px solid var(--z-border);
      border-radius: 20px;
      padding: 20px 24px 22px;
      display: flex;
      flex-direction: column;
      gap: 6px;
      max-width: 760px;
      margin: 0 auto;
    }
    .head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
    }
    h2 {
      margin: 0;
      font-family: var(--z-font-head);
      font-size: 20px;
    }
    .chip {
      padding: 3px 10px;
      border-radius: 999px;
      background: var(--z-info-bg);
      font-size: 12px;
      color: var(--z-muted);
    }
    .stage {
      width: 100%;
      height: auto;
      overflow: visible;
    }
    .glow0 {
      stop-color: var(--z-charge);
      stop-opacity: 0.08;
    }
    .glow1 {
      stop-color: var(--z-charge);
      stop-opacity: 0;
    }
    .track {
      fill: none;
      stroke: var(--z-border);
      stroke-width: 2;
      stroke-linecap: round;
    }
    .track.lit {
      opacity: 0.55;
    }
    .track.sun,
    .dot.sun {
      stroke: var(--z-solar);
      fill: var(--z-solar);
    }
    .track.grid,
    .dot.grid {
      stroke: var(--z-hold-b, var(--z-muted));
      fill: var(--z-hold-b, var(--z-muted));
    }
    .track.bat,
    .dot.bat {
      stroke: var(--z-deliver);
      fill: var(--z-deliver);
    }
    .track.lit {
      fill: none;
    }
    .dot {
      stroke: none !important;
      filter: drop-shadow(0 0 3px rgba(0, 0, 0, 0.15));
    }
    .hub {
      fill: var(--z-border);
    }
    .halo {
      fill: none;
      stroke: transparent;
      stroke-width: 10;
    }
    .disc {
      fill: var(--z-card);
      stroke: var(--z-border);
      stroke-width: 1.5;
    }
    .ring {
      fill: none;
      stroke: var(--z-track);
      stroke-width: 5;
    }
    .solar.active .ring {
      stroke: var(--z-solar);
    }
    .grid.active .ring {
      stroke: var(--z-hold-b, var(--z-muted));
    }
    .house .ring {
      stroke: var(--z-charge);
    }
    .battery.active .ring {
      stroke: var(--z-track);
    }
    .solar.active .halo {
      stroke: var(--z-solar);
      opacity: 0.18;
    }
    .battery.active .halo {
      stroke: var(--z-deliver);
      opacity: 0.18;
    }
    .socring {
      fill: none;
      stroke: var(--z-export);
      stroke-width: 5;
      stroke-linecap: round;
    }
    .icon {
      fill: none;
      stroke: var(--z-text);
      stroke-width: 1.4;
      stroke-linecap: round;
      stroke-linejoin: round;
    }
    text {
      fill: var(--z-text);
    }
    .label {
      font-size: 12px;
      letter-spacing: 0.08em;
      fill: var(--z-muted);
      font-weight: 600;
    }
    .value {
      font-family: var(--z-font-head);
      font-size: 24px;
      font-weight: 700;
    }
    .sub {
      font-size: 13px;
      fill: var(--z-muted);
    }
    .sum {
      margin: 0;
      font-size: 14px;
      line-height: 1.5;
      color: var(--z-muted);
      text-align: center;
    }
    .skeleton {
      height: 420px;
      border-radius: 16px;
      background: var(--z-track);
    }
    @media (prefers-reduced-motion: reduce) {
      .dot {
        display: none;
      }
      .track.lit {
        opacity: 1;
      }
    }
    @media (max-width: 600px) {
      .card {
        padding: 14px;
      }
      /* The drawing shrinks with the screen; the text in it should not. */
      .label {
        font-size: 20px;
      }
      .value {
        font-size: 36px;
      }
      .sub {
        font-size: 20px;
      }
      .head {
        flex-wrap: wrap;
      }
    }
  `;
	}
};
R([T({ attribute: !1 })], In.prototype, "now", void 0), R([T({ attribute: !1 })], In.prototype, "uiLang", void 0), R([T()], In.prototype, "locale", void 0), R([E()], In.prototype, "narrow", void 0), In = R([r("zephyr-flow")], In);
// src/now.ts
var Ln = /* @__PURE__ */ new Set([
	"delivering",
	"charging_solar",
	"plan_charge",
	"plan_hold",
	"plan_export"
]), Rn = /* @__PURE__ */ new Set([
	"p1_missing",
	"p1_lost",
	"p1_stale",
	"p1_too_slow",
	"no_set",
	"blocked",
	"temperature"
]);
function zn(e) {
	return !e || Ln.has(e) ? "hide" : Rn.has(e) ? "warn" : "note";
}
function Bn(e) {
	if (!e) return null;
	for (let [t, n] of Object.entries(e)) if (t.startsWith("update.") && String(n.attributes?.release_url ?? "").toLowerCase().includes("github.com/cardinal808/zephyr/")) return n;
	return null;
}
var Vn = (e) => String(e ?? "").replace(/^v/i, "");
function Hn(e, t) {
	let n = Vn(e);
	if (!t) return {
		kind: "version",
		running: n
	};
	let r = Vn(t.attributes.installed_version), i = Vn(t.attributes.latest_version);
	return r && n && r !== n ? {
		kind: "restart",
		running: n,
		installed: r
	} : t.state === "on" && i && i !== n ? {
		kind: "update",
		running: n,
		latest: i,
		entity: t.entity_id,
		url: typeof t.attributes.release_url == "string" ? t.attributes.release_url : null,
		busy: t.attributes.in_progress === !0 || typeof t.attributes.in_progress == "number"
	} : {
		kind: "version",
		running: n
	};
}
function Un(e, t) {
	let n = Math.round(e), r = n > 0 ? "+" : n < 0 ? "−" : "", i = Math.abs(n) <= 50 ? "zero" : n > 0 ? "import" : "export";
	return {
		text: `${r}${D(Math.abs(n), t, 0)} W`,
		kind: i
	};
}
function Wn(e) {
	let t = (t) => Math.max(0, Math.round(e[t] ?? 0)), n = t("solar_battery"), r = t("grid_battery"), i = t("solar_grid"), a = t("battery_grid"), o = (e) => e >= 1, s = o(n) && o(r) ? "sun_grid" : o(r) ? "grid" : "sun", c = o(i) && o(a) ? "sun_batt" : o(a) ? "batt" : "sun";
	return [
		{
			key: "solar_house",
			from: "sun",
			to: "house",
			w: t("solar_house")
		},
		{
			key: "battery_house",
			from: "batt",
			to: "house",
			w: t("battery_house")
		},
		{
			key: "grid_house",
			from: "grid",
			to: "house",
			w: t("grid_house")
		},
		{
			key: "to_battery",
			from: s,
			to: "battery",
			w: n + r
		},
		{
			key: "to_grid",
			from: c,
			to: "grid",
			w: i + a
		}
	];
}
function Gn(e) {
	return e.live || e.grid_w === null || e.grid_measured_w === null || e.grid_measured_w === void 0 || e.battery_w === null ? e.battery_w : e.battery_w + e.grid_w - e.grid_measured_w;
}
function Kn(e) {
	return !e.live && e.grid_measured_w !== null && e.grid_measured_w !== void 0;
}
function qn(e, t, n = 0) {
	return Kn(e) ? t === "measured" ? jn(e.solar_w, e.grid_measured_w ?? null, e.battery_w, n) : jn(e.solar_w, e.grid_w, Gn(e), n) : jn(e.solar_w, e.grid_w, e.battery_w, n);
}
var Jn = 50;
function Yn(e) {
	let { soc: t, battery_w: n, capacity_kwh: r } = e;
	if (t === null || n === null || r === null || r <= 0 || Math.abs(n) < Jn) return null;
	let i = n > 0, a = i ? e.max_soc : e.min_soc + Math.max(0, e.buffer_pct ?? 0), o = Math.abs(a - t) / 100 * r;
	return (i ? a - t : t - a) <= 0 || o <= 0 ? null : {
		kind: i ? "full" : "empty",
		minutes: Math.round(o / (Math.abs(n) / 1e3) * 60)
	};
}
// src/house.ts
var Xn = {}, W = {
	sun: "var(--h-sun)",
	batt: "var(--h-batt)",
	house: "var(--h-house)",
	grid: "var(--h-grid)",
	ev: "var(--h-ev)",
	exp: "var(--h-exp)"
};
Object.assign(Xn, {
	sun: W.sun,
	batt: W.batt,
	grid: W.grid
});
var Zn = {
	sun: "<circle cx=\"12\" cy=\"12\" r=\"4\"/><path d=\"M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4\"/>",
	batt: "<rect x=\"7\" y=\"4\" width=\"10\" height=\"17\" rx=\"2\"/><path d=\"M10 2h4M12 9v6M9 12h6\"/>",
	house: "<path d=\"M3 11l9-7 9 7M5 10v10h14V10M10 20v-5h4v5\"/>",
	ev: "<path d=\"M5 16l1.5-5a2 2 0 0 1 2-1.5h7a2 2 0 0 1 2 1.5L19 16M4 16h16v3H4zM7 19v2M17 19v2\"/>",
	grid: "<path d=\"M8 22L12 3l4 19M6 8h12M5 12h14M9.5 15h5M12 3V1\"/>",
	export: "<circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"M8 15l8-6M12 9h4v4\"/>",
	wash: "<rect x=\"4\" y=\"3\" width=\"16\" height=\"18\" rx=\"2\"/><circle cx=\"12\" cy=\"13\" r=\"4.5\"/><path d=\"M7 6h3\"/>",
	leaf: "<path d=\"M4 20C4 10 10 4 20 4c0 10-6 16-16 16zM4 20l9-9\"/>"
};
function Qn(e) {
	let t = {};
	for (let n of e) n.shown && (t[n.floor] ??= []).push(n);
	return t;
}
var $n = 3e5;
function er(e, t, n, r = $n) {
	if (e.length <= 2) return {
		devs: e,
		ranking: void 0
	};
	let i = t !== void 0 && t.ids.length === e.length && e.every((e) => t.ids.includes(e.id)) && n - t.at < r ? t : {
		ids: e.map((e, t) => ({
			d: e,
			i: t
		})).sort((e, t) => (t.d.power_w ?? 0) - (e.d.power_w ?? 0) || e.i - t.i).map((e) => e.d.id),
		at: n
	}, a = new Map(i.ids.map((e, t) => [e, t]));
	return {
		devs: [...e].sort((e, t) => (a.get(e.id) ?? 0) - (a.get(t.id) ?? 0)),
		ranking: i
	};
}
var tr = [
	"roof",
	"shed_solar",
	"battery",
	"grid",
	"ev",
	"home",
	"attic",
	"first",
	"ground",
	"shed"
];
function nr(e, t, n = 50) {
	let r = Object.keys(e).reduce((t, n) => e[n] > e[t] ? n : t);
	return e[r] < 10 ? null : t && t !== r && e[r] < e[t] + n && e[t] >= 10 ? t : r;
}
function rr(e) {
	let t = [], n = (n, r) => {
		let i = r.map(([t, n]) => [n, e[t] ?? 0]).filter(([, e]) => e >= 10);
		i.length && t.push({
			from: n,
			total: i.reduce((e, [, t]) => e + t, 0),
			to: i
		});
	};
	return n("sun", [
		["solar_house", "house"],
		["solar_battery", "battery"],
		["solar_grid", "grid"]
	]), n("batt", [["battery_house", "house"], ["battery_grid", "grid"]]), n("grid", [["grid_house", "house"], ["grid_battery", "battery"]]), t;
}
var ir = .24;
function ar(e, t, n, r) {
	let i = Math.min(e[0], .76) * n, a = i + ir * n, o = e[1] * r + .035 * n, s = t[0] * n, c = t[1] * r, l = s < i ? i : s > a ? a : s;
	return l === s ? [[s, o], [s, c]] : [
		[l, o],
		[s, o],
		[s, c]
	];
}
var or = 1800, sr = 1150, cr = 1230;
function lr(e) {
	let t = e === 3;
	return {
		storeys: e,
		bus: [52, 1030],
		battery: {
			from: [416, t ? 524 : 494],
			y: 52
		},
		shedSolar: {
			from: [486, t ? 437 : 407],
			y: 80
		},
		roof: { from: [931, t ? 354 : 399] },
		floors: t ? {
			attic: 410,
			first: 580,
			ground: 770
		} : {
			first: 555,
			ground: 745
		},
		rest: {
			y: t ? 730 : 705,
			x: 1106
		},
		ev: {
			y: t ? 968 : 935,
			to: [722, t ? 912 : 884]
		},
		grid: {
			y: 1030,
			x: 1290
		},
		boxes: {
			header: [
				1300,
				24,
				450,
				132
			],
			home: [
				1300,
				196,
				450,
				104
			],
			attic: [
				1300,
				418,
				450,
				88
			],
			first: t ? [
				1300,
				596,
				450,
				88
			] : [
				1300,
				504,
				450,
				112
			],
			ground: t ? [
				1300,
				796,
				450,
				88
			] : [
				1300,
				756,
				450,
				88
			],
			grid: [
				1300,
				990,
				450,
				80
			],
			roof: [
				36,
				104,
				280,
				112
			],
			shed_solar: [
				36,
				228,
				280,
				112
			],
			battery: [
				36,
				352,
				280,
				172
			],
			shed: [
				36,
				540,
				280,
				100
			],
			ev: [
				36,
				980,
				280,
				88
			]
		},
		pointers: {
			roof: [[316, 160], t ? [600, 300] : [640, 290]],
			shed_solar: [[316, 284], [452, t ? 470 : 440]],
			battery: [[316, 440], [408, t ? 520 : 490]],
			shed: [[316, 590], [528, t ? 546 : 516]],
			ev: [[316, 1010], [700, t ? 930 : 900]]
		}
	};
}
function ur(e, t = 10) {
	let n = [...e].sort((e, t) => e.y - t.y), r = [], i = 0;
	for (let e = 0; e < n.length - 1; e++) i += n[e].w, n[e + 1].y !== n[e].y && r.push({
		y0: n[e].y,
		y1: n[e + 1].y,
		w: Math.abs(i),
		dir: Math.abs(i) < t ? 0 : i > 0 ? 1 : -1
	});
	return r;
}
function dr(e, t, n, r) {
	let i = [], a = t;
	for (let t of e) {
		let e = Math.max(t.want - t.h / 2, a);
		i.push(e), a = e + t.h + r;
	}
	let o = n;
	for (let n = e.length - 1; n >= 0; n--) {
		let a = Math.min(i[n], o - e[n].h);
		i[n] = Math.max(a, n === 0 ? t : a), o = i[n] - r;
	}
	return Object.fromEntries(e.map((e, t) => [e.k, Math.round(i[t])]));
}
function fr(e, t) {
	return t === 2 && e === "attic" ? "first" : e;
}
function pr(e, t) {
	return e[0] === t[0] || e[1] === t[1] ? [e, t] : [
		e,
		[t[0], e[1]],
		t
	];
}
var G = class extends w {
	constructor(...e) {
		super(...e), this.uiLang = "en", this.locale = "en", this.base = "", this.dom = null, this.ranking = {}, this.measured = { y: {} }, this.ownUrl = null, this.ownSigned = -1;
	}
	tr(e, t = {}) {
		return F(this.uiLang, e, t);
	}
	w(e) {
		return k(e ?? 0, this.locale);
	}
	devW(e) {
		return lt(this.now?.excluded, e.id) ? b`<i class="soon" title=${this.tr("airco.pending_more")}
        >${this.tr("airco.on_pending")}</i
      >` : e.meter_note?.kind === "shared" ? b`<i class="nobat">${this.tr("house.shared_meter")}</i>` : e.meter_note?.kind === "with" ? b`<i class="nobat"
        >${this.tr("house.shared_with", { name: e.meter_note.name })}</i
      >` : b`${this.w(e.power_w)}${(e.excluded_w ?? 0) > 0 ? b` <i class="nobat">${this.tr("house.not_from_battery")}</i>` : C}`;
	}
	render() {
		let e = this.now;
		if (!e) return b`<section class="card skeleton"></section>`;
		let t = this.devices(), n = qn(e, "measured", e.excluded?.active ? e.excluded.power_w ?? 0 : 0), r = t.find((e) => e.kind === "ev") ?? null, i = this.items(e, t), a = this.view?.picture ?? null, o = ((this.view?.house_style ?? "default") === "alt" ? "alt" : "default") == "alt" ? 2 : 3;
		return b`<section class="card" aria-label=${this.tr("house.title")}>
      ${a ? this.ownStage(a, i) : this.newStage(i, o)}
      ${this.bar(n, r)}
      ${Kn(e) ? b`<p class="scenario">${this.tr("house.measured_shadow")}</p>` : C}
      ${this.list(t, Math.max(0, n.house - this.known(t)), a ? 3 : o)}
    </section>`;
	}
	devices() {
		return Sr(this.view?.devices ?? [], (e) => this.tr(e));
	}
	known(e) {
		return e.filter((e) => e.shown && e.kind !== "ev").reduce((e, t) => e + (t.power_w ?? 0), 0);
	}
	items(e, t) {
		let n = qn(e, "measured", e.excluded?.active ? e.excluded.power_w ?? 0 : 0), r = t.find((e) => e.kind === "ev") ?? null, i = Qn(t.filter((e) => e.kind !== "ev")), a = Math.max(0, n.house - this.known(t)), o = e.solar_external_shed_w ?? 0, s = Math.max(0, (e.solar_external_w ?? 0) - o), c = (e.solar_sets_w ?? 0) + o, l = e.curtail?.active ? e.curtail : null, u = (e) => (i[e] ?? []).reduce((e, t) => e + (t.power_w ?? 0), 0), d = (t) => ({
			...this.floorItem(t, i[t] ?? [], null, e),
			power: t === "shed" ? 0 : u(t)
		});
		return {
			roof: {
				color: W.sun,
				icon: "sun",
				title: b`<b>${this.tr("house.roof")}</b>`,
				lines: [b`<b>${this.w(s)}</b
            >${l ? b` <span class="red">${this.curtailText(l)}</span>` : C}`],
				power: s
			},
			shed_solar: {
				color: W.sun,
				icon: "sun",
				title: b`<b>${this.tr("house.shed_solar")}</b>`,
				lines: [b`<b>${this.w(c)}</b>`],
				power: c
			},
			battery: {
				color: W.batt,
				icon: "batt",
				title: b`<b class="fit"
          >${this.view?.battery_label ?? this.tr("house.battery")}</b
        >`,
				lines: [b`${this.tr(n.battery > 10 ? "house.charging" : n.battery < -10 ? "house.delivering" : "house.idle")}
            <b
              >${Math.abs(n.battery) > 10 ? this.w(Math.abs(n.battery)) : ""}</b
            >
            ${e.soc === null ? C : b` | SoC ${j(e.soc, this.locale)}`}
            ${e.curtail?.export_blocked ? b` <span class="red">${this.tr("flow.export_blocked")}</span>` : C}`],
				power: Math.abs(n.battery)
			},
			grid: {
				color: W.grid,
				icon: "grid",
				title: b`<b>${this.tr("house.grid")}</b>`,
				lines: [b`${this.tr("house.import")}
            <b>${this.w(Math.max(0, n.grid))}</b>`, b`${this.tr("house.export")}
            <b>${this.w(Math.max(0, -n.grid))}</b>`],
				power: Math.abs(n.grid)
			},
			ev: {
				color: W.batt,
				icon: "ev",
				title: b`<b>${this.tr("house.ev")}</b>`,
				lines: [b`<b>${r ? this.w(r.power_w) : "–"}</b>`],
				active: !!r,
				power: r?.power_w ?? 0
			},
			home: {
				color: W.house,
				icon: "house",
				title: b`<b>${this.tr("house.home")}</b>`,
				lines: [b`${this.tr("house.total")} <b>${this.w(n.house)}</b>`, b`${this.tr("house.rest_of")} <b>${this.w(a)}</b>`],
				power: a
			},
			attic: d("attic"),
			first: d("first"),
			ground: d("ground"),
			shed: d("shed")
		};
	}
	connectedCallback() {
		super.connectedCallback(), this.resize = new ResizeObserver(() => this.measure()), this.resize.observe(this);
	}
	disconnectedCallback() {
		super.disconnectedCallback(), this.resize?.disconnect();
	}
	updated() {
		this.measure();
	}
	measure() {
		let e = this.renderRoot.querySelector(".stage.new");
		if (!e || !e.clientHeight) return;
		let t = e.getBoundingClientRect(), n = sr / t.height, r = or / t.width, i = {};
		for (let r of e.querySelectorAll(".lcol [data-k], .rcol [data-k]")) {
			let e = r.getBoundingClientRect();
			i[r.dataset.k] = Math.round((e.top + e.height / 2 - t.top) * n);
		}
		let a = e.querySelector(".lcol")?.getBoundingClientRect(), o = e.querySelector(".rcol")?.getBoundingClientRect(), s = lr(this.view?.house_style === "alt" ? 2 : 3).floors, c = [...e.querySelectorAll(".boxes > .fbox")].map((e) => ({
			k: e.dataset.k,
			want: (s[e.dataset.k] ?? 0) - 60,
			h: e.getBoundingClientRect().height * n
		})), l = o ? dr(c, (o.bottom - t.top) * n + 28, 966, 24) : {};
		for (let e of c) i[e.k] = Math.round((l[e.k] ?? 0) + e.h / 2);
		let u = {
			y: i,
			top: l,
			lx: a ? Math.round((a.right - t.left) * r) : void 0,
			rx: o ? Math.round((o.left - t.left) * r) : void 0
		}, d = this.measured;
		(Object.keys({
			...i,
			...d.y
		}).some((e) => Math.abs((i[e] ?? -99) - (d.y[e] ?? -99)) > 2) || Math.abs((u.lx ?? 0) - (d.lx ?? 0)) > 2 || Math.abs((u.rx ?? 0) - (d.rx ?? 0)) > 2 || Object.keys(l).some((e) => Math.abs(l[e] - (d.top?.[e] ?? -99)) > 2)) && (this.measured = u);
	}
	mainColor(e) {
		let t = nr({
			sun: e.solar - e.paths.solar_battery,
			batt: Math.max(0, -e.battery),
			grid: Math.max(0, e.grid)
		}, this.dom);
		return t !== this.dom && queueMicrotask(() => this.dom = t), t ? Xn[t] : W.house;
	}
	newStage(e, t) {
		let n = lr(t), r = this.now, i = qn(r, "measured", r.excluded?.active ? r.excluded.power_w ?? 0 : 0), a = this.mainColor(i), o = i.battery, s = this.devices().filter((e) => e.kind !== "ev" && e.shown), c = (e) => s.filter((n) => fr(n.floor, t) === e), l = (e) => c(e).reduce((e, t) => e + (t.power_w ?? 0), 0), u = this.measured, d = Object.keys(n.floors).map((e) => ({
			k: e,
			y: n.floors[e],
			w: l(e)
		})), f = (e) => u.y[e] !== void 0 && e !== "ev" ? [[u.lx ?? 316, u.y[e]], n.pointers[e][1]] : n.pointers[e], p = e.ev.active ? e.ev.power : 0, m = d.find((e) => e.k === "ground")?.w ?? 0, h = d.filter((e) => e.k !== "ground"), g = e.home.power + m, ee = [
			{
				y: n.battery.y,
				w: -o
			},
			{
				y: n.shedSolar.y,
				w: e.shed_solar.power
			},
			{
				y: n.roof.from[1],
				w: e.roof.power
			},
			...h.map((e) => ({
				y: e.y,
				w: -e.w
			})),
			{
				y: n.rest.y,
				w: -g
			},
			{
				y: n.ev.y,
				w: -p
			},
			{
				y: n.grid.y,
				w: i.grid
			}
		], te = ee.some((e) => Math.abs(e.w) >= 10), _ = cr, ne = (e, t) => t ? [...e].reverse() : e, re = [
			n.battery.from,
			[n.battery.from[0], n.battery.y],
			[_, n.battery.y]
		], ie = [
			n.shedSolar.from,
			[n.shedSolar.from[0], n.shedSolar.y],
			[_, n.shedSolar.y]
		], ae = [n.roof.from, [_, n.roof.from[1]]], oe = [[n.grid.x, n.grid.y], [_, n.grid.y]], se = [
			[_, n.ev.y],
			[n.ev.to[0], n.ev.y],
			n.ev.to
		], ce = [[_, n.rest.y], [n.rest.x, n.rest.y]], le = (e) => this.tr(`house.to_${e}`), v = (e) => Math.abs(e) >= 10, ue = [
			[
				[_, n.battery.y],
				W.batt,
				o
			],
			[
				n.battery.from,
				W.batt,
				o
			],
			[
				[_, n.shedSolar.y],
				W.sun,
				e.shed_solar.power
			],
			[
				n.shedSolar.from,
				W.sun,
				e.shed_solar.power
			],
			[
				[_, n.roof.from[1]],
				W.sun,
				e.roof.power
			],
			[
				n.roof.from,
				W.sun,
				e.roof.power
			],
			[
				[_, n.grid.y],
				W.grid,
				i.grid
			],
			...h.map((e) => [
				[_, e.y],
				a,
				e.w
			]),
			[
				[_, n.rest.y],
				a,
				g
			],
			[
				[_, n.ev.y],
				a,
				p
			]
		], de = n.boxes, fe = (e) => e.name ?? this.tr(`stroom.kind_${e.kind}`), pe = (e) => {
			let t = u.top?.[e] ?? (n.floors[e] ?? 0) - 44, i = er(c(e), this.ranking[e], Date.now());
			i.ranking ? this.ranking[e] = i.ranking : delete this.ranking[e];
			let o = i.devs;
			return this.nbox(null, {
				key: e,
				cap: this.tr(`settings.floors.${e}`),
				color: a,
				accent: !0,
				cls: "fbox",
				style: e === "shed" ? void 0 : `top:${t / sr * 100}%`,
				lines: o.length ? o.map((e) => b`<span
                  class=${(e.power_w ?? 0) >= 10 || lt(r.excluded, e.id) ? "dl" : "dl dim"}
                  >${fe(e)} <b>${this.devW(e)}</b></span
                >`) : [b`<span class="dim">–</span>`]
			});
		}, y = this.view?.battery_label, me = this.tr(o > 10 ? "house.charging" : o < -10 ? "house.delivering" : "house.idle");
		return b`<div class="stage new">
      <img
        src=${`${this.base}/house-${t}.webp`}
        alt=""
        draggable="false"
      />
      <svg viewBox="0 0 ${or} ${sr}" aria-hidden="true">
        ${[
			"roof",
			"shed_solar",
			"battery",
			"ev"
		].map((t) => t === "ev" && !e.ev.active ? C : x`<path d=${`M${f(t).map((e) => e.join(" ")).join(" L")}`} class="pointer2"></path>
              <circle cx=${f(t)[1][0]} cy=${f(t)[1][1]} r="4" class="pdot"></circle>`)}
        ${c("shed").length ? x`<path d=${`M${f("shed").map((e) => e.join(" ")).join(" L")}`} class="pointer2"></path>` : C}
        ${te ? this.bus(n.bus, a, ee) : C}
        ${this.bead(ne(re, o > 0), W.batt, Math.abs(o), o > 0)}
        ${this.bead(ie, W.sun, e.shed_solar.power)}
        ${this.bead(ae, W.sun, e.roof.power)}
        ${this.bead(ne(oe, i.grid < 0), W.grid, Math.abs(i.grid))}
        ${h.map((e) => this.bead([[_, e.y], [n.rest.x, e.y]], a, e.w, !0))}
        ${this.bead(ce, a, g, !0)} ${this.bead(se, a, p, !0)}
        ${ue.map(([e, t, n]) => v(n) ? this.joint(e, t) : C)}
        ${v(o) ? this.pill([700, n.battery.y], `${this.tr("house.battery")} ${this.w(Math.abs(o))} ${le(o > 0 ? "battery" : "house")}`, W.batt) : C}
        ${v(e.shed_solar.power) ? this.pill([900, n.shedSolar.y], `${this.tr("house.shed_short")} ${this.w(e.shed_solar.power)}`, W.sun) : C}
        ${v(e.roof.power) ? this.pill([1085, n.roof.from[1]], `${this.tr("house.roof_short")} ${this.w(e.roof.power)}`, W.sun) : C}
        ${v(e.home.power) ? this.pill([1160, n.rest.y - 34], `${this.tr("house.rest")} ${this.w(e.home.power)}`, a) : C}
        ${v(p) ? this.pill([960, n.ev.y], this.w(p), a) : C}
        ${v(i.grid) ? this.pill([1120, n.grid.y], `${this.tr("house.grid")} ${this.w(Math.abs(i.grid))} ${le(i.grid > 0 ? "house" : "grid")}`, W.grid) : C}
      </svg>
      <div class="boxes">
        <div class="rcol">
          ${this.nbox(null, {
			key: "home",
			cap: this.tr("house.home"),
			color: a,
			frame: !0,
			big: this.w(i.house),
			lines: this.header(i.paths).lines
		})}
        </div>
        ${d.map((e) => pe(e.k))}
        ${this.nbox(de.grid, {
			cap: this.tr("house.grid"),
			color: W.grid,
			frame: !0,
			lines: [i.grid >= 10 ? b`<b class="strong" style="color:var(--h-grid)"
                  >${this.tr("house.import_t")} ${this.w(i.grid)}</b
                >` : i.grid <= -10 ? b`<b class="strong" style="color:var(--h-batt)"
                    >${this.tr("house.export_t2")} ${this.w(-i.grid)}</b
                  >` : b`<span class="dim">${this.tr("house.grid_zero")}</span>`]
		})}
        <div class="lcol">
          ${this.nbox(null, {
			key: "roof",
			cap: this.tr("house.roof_box"),
			color: W.sun,
			accent: !0,
			big: this.w(e.roof.power),
			lines: e.roof.lines.slice(1),
			extra: r.curtail?.active ? b`<span class="red">${this.curtailText(r.curtail)}</span>` : void 0
		})}
          ${this.nbox(null, {
			key: "shed_solar",
			cap: this.tr("house.shed_box"),
			color: W.sun,
			accent: !0,
			big: this.w(e.shed_solar.power),
			lines: []
		})}
          ${this.nbox(null, {
			key: "battery",
			cap: this.tr("house.battery"),
			color: W.batt,
			accent: !0,
			lines: [
				...y ? [b`<span class="dim small">${y}</span>`] : [],
				b`<b
                class="strong"
                style=${v(o) ? "color:var(--h-batt)" : ""}
                >${me}${v(o) ? ` ${this.w(Math.abs(o))}` : ""}</b
              >`,
				...r.soc === null ? [] : [b`<b>${j(r.soc, this.locale)}</b>`],
				...r.curtail?.export_blocked ? [b`<span class="red"
                      >${this.tr("flow.export_blocked")}</span
                    >`] : []
			]
		})}
          ${c("shed").length ? pe("shed") : C}
        </div>
        ${this.nbox(de.ev, {
			cap: this.tr("house.ev"),
			color: a,
			accent: !0,
			off: !e.ev.active,
			big: e.ev.active ? this.w(p) : "–",
			lines: []
		})}
      </div>
    </div>`;
	}
	bus(e, t, n) {
		let r = cr, i = n.filter((e) => Math.abs(e.w) >= 10).map((e) => e.y), a = [Math.min(...i), Math.max(...i)], o = `M${r} ${a[0]} L${r} ${a[1]}`;
		return x`<path d=${o} class="busglow" style=${`stroke:${t}`}></path>
      <path d=${o} class="buscore" style=${`stroke:${t}`}></path>
      <path d=${o} class="busshine"></path>
      ${ur(n).map((e) => e.dir === 0 || e.y1 <= a[0] || e.y0 >= a[1] ? C : this.beads(e.dir > 0 ? `M${r} ${e.y0} L${r} ${e.y1}` : `M${r} ${e.y1} L${r} ${e.y0}`, t, e.w))}`;
	}
	bead(e, t, n, r = !1) {
		if (n < 10) return C;
		let i = `M${e.map((e) => e.join(" ")).join(" L")}`;
		return x`<path d=${i} class="nglow" style=${`stroke:${t}`}></path>
      <path d=${i} class="ncore" style=${`stroke:${t}`}></path>
      ${this.beads(i, t, n)}
      ${r ? this.arrowAt(e, t) : C}`;
	}
	beads(e, t, n) {
		let r = `animation-duration:${Math.max(.5, 1.7 - n / 3e3).toFixed(2)}s`;
		return x`<path d=${e} class="bead" style=${`stroke:${t};${r}`}></path>
      <path d=${e} class="beadc" style=${r}></path>`;
	}
	arrowAt(e, t) {
		let [n, r] = e.slice(-2), i = Math.atan2(r[1] - n[1], r[0] - n[0]) * 180 / Math.PI;
		return x`<path d="M0 0 l-14 -8 l0 16 z" style=${`fill:${t}`}
      transform=${`translate(${r[0]} ${r[1]}) rotate(${i.toFixed(1)})`}></path>`;
	}
	joint(e, t) {
		return x`<circle cx=${e[0]} cy=${e[1]} r="7" class="joint" style=${`stroke:${t}`}></circle>`;
	}
	pill(e, t, n) {
		let r = t.length * 10.4 + 30;
		return x`<g class="pill">
      <rect x=${e[0] - r / 2} y=${e[1] - 15} width=${r} height="30" rx="15" style=${`stroke:${n}`}></rect>
      <text x=${e[0]} y=${e[1] + 6.5}>${t}</text>
    </g>`;
	}
	nbox(e, t) {
		let n = e ? `left:${e[0] / or * 100}%;top:${e[1] / sr * 100}%;width:${e[2] / or * 100}%;min-height:${e[3] / sr * 100}%;--c:${t.color}` : `--c:${t.color};${t.style ?? ""}`;
		return b`<div class=${`nbox${t.accent ? " accent" : ""}${t.frame ? " frame" : ""}${t.off ? " off" : ""}${t.cls ? ` ${t.cls}` : ""}`} style=${n} data-k=${t.key ?? ""}>
      <span class="cap">${t.cap}</span>
      ${t.big === void 0 ? C : b`<span class="big">${t.big}</span>`}
      ${t.lines.map((e) => b`<span class="nl">${e}</span>`)}
      ${t.extra ? b`<span class="nl">${t.extra}</span>` : C}
    </div>`;
	}
	ownStage(e, t) {
		let n = e.width || 1600, r = e.height || 1200, i = tr.filter((t) => !e.hidden.includes(t) && e.items[t]?.box), a = this.now, o = qn(a, "measured", a.excluded?.active ? a.excluded.power_w ?? 0 : 0), s = (t) => {
			let a = e.items[t]?.point;
			return a && i.includes(t) ? [a[0] * n, a[1] * r] : null;
		}, c = s("home"), l = this.mainColor(o), u = c ? x`${[
			[
				"roof",
				W.sun,
				t.roof.power,
				!1
			],
			[
				"shed_solar",
				W.sun,
				t.shed_solar.power,
				!1
			],
			[
				"battery",
				W.batt,
				Math.abs(o.battery),
				o.battery > 0
			],
			[
				"grid",
				W.grid,
				Math.abs(o.grid),
				o.grid < 0
			]
		].map(([e, t, n, r]) => {
			let i = s(e);
			if (!i) return C;
			let a = pr(i, c);
			return this.line(r ? [...a].reverse() : a, t, n);
		})}
        ${[
			"ev",
			"attic",
			"first",
			"ground"
		].map((e) => {
			let n = s(e);
			return n && (e !== "ev" || t.ev.active) ? this.line(pr(n, c).reverse(), l, t[e].power) : C;
		})}
        ${this.dot(c, l)}` : C;
		return b`<div class="stage own" style=${`aspect-ratio:${n}/${r}`}>
      ${this.ownUrl ? b`<img src=${this.ownUrl} alt="" draggable="false" />` : C}
      <svg viewBox="0 0 ${n} ${r}" aria-hidden="true">
        ${u}
        ${i.map((i) => {
			let a = e.items[i];
			if (!a?.point || !a.box) return C;
			let o = ar(a.box, a.point, n, r), s = o[o.length - 1], u = i === "home" ? l : t[i].color;
			return c ? x`<path d=${`M${o.map((e) => e.join(" ")).join(" L")}`} class="pointer" style=${`stroke:${u}`}></path>${this.dot(s, u)}` : x`${this.line(o, u, t[i].power)}${this.dot(s, u)}`;
		})}
      </svg>
      <div class="boxes">
        ${i.map((n) => {
			let [r, i] = e.items[n]?.box ?? [0, 0], a = n === "home" ? {
				...t.home,
				color: l,
				lines: [...t.home.lines, ...rr(o.paths).length ? this.header(o.paths).lines : []]
			} : t[n];
			return this.placed(r, i, a);
		})}
      </div>
    </div>`;
	}
	willUpdate() {
		let e = this.view?.picture;
		e && this.sign && e.version !== this.ownSigned && (this.ownSigned = e.version, this.sign(`/api/zephyr/house_picture?v=${e.version}`).then((e) => this.ownUrl = e, () => this.ownSigned = -1));
	}
	header(e) {
		let t = (e) => this.tr(`house.src_${e}`), n = (e) => this.tr(`house.dst_${e}`), r = e ? rr(e) : [];
		return {
			color: "#23435a",
			icon: "leaf",
			title: b`<b class="big">${this.tr("house.title")}</b>`,
			lines: r.length ? r.flatMap((e) => e.to.map(([r, i]) => b`${t(e.from)} → ${n(r)} <b>${this.w(i)}</b>`)) : [this.tr("house.sub")],
			power: 0
		};
	}
	curtailText(e) {
		return e.percent === null ? e.switch_on ? this.tr("flow.inverter_off") : "" : this.tr("flow.curtailed", { pct: e.percent });
	}
	floorItem(e, t, n, r) {
		let i = t.map((e) => b`${e.name ?? this.tr(`stroom.kind_${e.kind}`)}
          <b class=${(e.power_w ?? 0) >= 10 ? "" : "dim"}>${this.devW(e)}</b>`);
		return n !== null && i.push(b`${this.tr("house.rest")} <b>${this.w(n)}</b>`), e === "shed" && !i.length && r.soc !== null && i.push(b`${this.tr("house.battery")}
          <b>${j(r.soc, this.locale)}</b>`), {
			color: e === "shed" ? W.batt : W.house,
			icon: e === "shed" ? "batt" : e === "attic" ? "wash" : "house",
			title: b`<b>${this.tr(`settings.floors.${e}`)}</b>`,
			lines: [i.length ? b`${i.map((e, t) => b`${t ? b`<span class="sep"> · </span>` : C}${e}`)}` : b`<span class="dim">–</span>`]
		};
	}
	placed(e, t, n) {
		let r = `left:${Math.min(e, .76) * 100}%;top:${t * 100}%;width:${ir * 100}%;--c:${n.color}`;
		return this.boxHtml(r, n);
	}
	boxHtml(e, t) {
		return b`<div
      class=${t.active === !1 ? "box off" : "box"}
      style=${e}
    >
      <span class="ic"
        ><svg viewBox="0 0 24 24">${An(Zn[t.icon])}</svg></span
      >
      <span class="tx"
        >${t.title}${t.lines.map((e) => b`<span class="ln">${e}</span>`)}</span
      >
    </div>`;
	}
	line(e, t, n) {
		let r = `M${e.map((e) => e.join(" ")).join(" L")}`;
		return n < 10 ? C : x`<path d=${r} class="glow" style=${`stroke:${t}`}></path>
      <path d=${r} class="core" style=${`stroke:${t}`}></path>
      <path d=${r} class="dots" style=${`animation-duration:${Math.max(.5, 1.6 - n / 3e3)}s`}></path>`;
	}
	dot(e, t) {
		return x`<circle cx=${e[0]} cy=${e[1]} r="6" style=${`fill:${t}`}></circle>`;
	}
	bar(e, t) {
		return b`<div class="bar">
      ${[
			[
				"sun",
				W.sun,
				this.tr("house.sun"),
				this.w(e.solar),
				this.tr("house.production"),
				e.solar >= 10
			],
			[
				"batt",
				W.batt,
				this.tr("house.battery"),
				this.w(Math.abs(e.battery)),
				this.tr(e.battery > 10 ? "house.charging_l" : e.battery < -10 ? "house.delivering_l" : "house.idle_l"),
				Math.abs(e.battery) >= 10
			],
			[
				"house",
				W.house,
				this.tr("house.consumers"),
				this.w(e.house),
				this.tr("house.house"),
				!0
			],
			[
				"ev",
				W.ev,
				this.tr("house.ev"),
				t ? this.w(t.power_w) : "–",
				this.tr("house.ev_sub"),
				!!t && (t.power_w ?? 0) >= 10
			],
			[
				"grid",
				W.grid,
				this.tr("house.grid"),
				this.w(Math.max(0, e.grid)),
				this.tr("house.import_l"),
				e.grid >= 10
			],
			[
				"export",
				W.exp,
				this.tr("house.export_t"),
				this.w(Math.max(0, -e.grid)),
				this.tr("house.export_l"),
				e.grid <= -10
			]
		].map(([e, t, n, r, i, a]) => b`<div class=${a ? "" : "off"}>
            <span class="bic" style="--c:${t}"
              ><svg viewBox="0 0 24 24">${An(Zn[e])}</svg></span
            >
            <span class="bt">${n}</span><b>${r}</b
            ><span class="bs">${i}</span>
          </div>`)}
    </div>`;
	}
	list(e, t, n) {
		return b`<ul class="list">
      ${e.filter((e) => e.shown).map((e) => b`<li>
            <span
              >${e.name ?? this.tr(`stroom.kind_${e.kind}`)}
              <small
                >${this.tr(`settings.floors.${fr(e.floor, n)}`)}</small
              ></span
            ><b>${this.devW(e)}</b>
          </li>`)}
      <li><span>${this.tr("house.rest")}</span><b>${this.w(t)}</b></li>
    </ul>`;
	}
	static {
		this.styles = u`
    :host {
      display: block;
      grid-column: 1 / -1;
      /* Picture plus totals bar fit in one screen: 1700/1225 is the default picture's aspect ratio. */
      --house-max: calc((100vh - 300px) * var(--house-ar, 1.3878) + 30px);
    }
    .card {
      container: house / inline-size;
      max-width: var(--house-max);
      margin: 0 auto;
      background: var(--z-card);
      border: 1px solid var(--z-border);
      border-radius: 18px;
      padding: 14px;
      color: var(--z-text);
      font-family: var(--z-font);
      /* Next to the today cards: as high as they are, the bar at the bottom. */
      box-sizing: border-box;
      height: 100%;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: 14px;
    }
    .skeleton {
      min-height: 400px;
    }
    .stage {
      position: relative;
      border-radius: 12px;
      overflow: hidden;
      container-type: inline-size;
    }
    img {
      display: block;
      width: 100%;
      user-select: none;
    }
    .stage > svg {
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
    }
    .glow {
      fill: none;
      stroke-width: 11;
      opacity: 0.16;
    }
    .core {
      fill: none;
      stroke-width: 3;
      opacity: 0.95;
    }
    .dots {
      fill: none;
      stroke: #fff;
      stroke-width: 3;
      stroke-linecap: round;
      stroke-dasharray: 3 14;
      opacity: 0.85;
      animation: run 1s linear infinite;
    }
    .stage > svg .pointer {
      fill: none;
      stroke-width: 2;
      opacity: 0.7;
    }
    .stage > svg text.tag {
      font: 700 26px var(--z-font);
      paint-order: stroke;
      stroke: #0b1620;
      stroke-width: 7px;
    }
    @keyframes run {
      to {
        stroke-dashoffset: -17;
      }
    }
    .boxes {
      position: absolute;
      inset: 0;
      font-size: max(11px, 1.15cqw);
    }
    .box {
      position: absolute;
      box-sizing: border-box;
      display: flex;
      align-items: center;
      gap: 0.8cqw;
      padding: 0.4cqw 1cqw;
      background: rgba(12, 26, 36, 0.93);
      border: 2px solid var(--c);
      border-radius: 1.1cqw;
      color: #dbe8f2;
      overflow: hidden;
    }
    .box.off {
      opacity: 0.6;
    }
    .ic {
      flex: none;
      width: max(18px, 2.6cqw);
      height: max(18px, 2.6cqw);
      color: var(--c);
    }
    .ic svg,
    .bic svg {
      width: 100%;
      height: 100%;
      fill: none;
      stroke: currentColor;
      stroke-width: 1.8;
      stroke-linecap: round;
      stroke-linejoin: round;
    }
    .tx {
      display: flex;
      flex-direction: column;
      min-width: 0;
      line-height: 1.3;
    }
    .tx > b {
      color: #fff;
      font-weight: 600;
      font-size: max(11.5px, 1.1cqw);
      overflow: hidden;
    }
    .ln b {
      white-space: nowrap;
    }
    .tx > b.fit {
      font-size: max(11px, 0.95cqw);
      white-space: normal;
    }
    .tx .big {
      font-size: max(16px, 1.9cqw);
      font-weight: 700;
    }
    .ln {
      font-size: max(11px, 1.05cqw);
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }
    .ln b {
      color: #fff;
    }
    .ln b.dim,
    .dim {
      color: #8aa0b0;
      font-weight: 400;
    }
    .red {
      color: #ff8a8a;
      font-weight: 600;
    }
    .scenario {
      margin: 6px 2px 0;
      font-size: 12px;
      color: var(--z-muted);
    }
    .bar {
      display: flex;
      background: var(--h-box);
      border: 1px solid var(--z-border);
      border-radius: 16px;
      padding: 14px 6px;
    }
    .bar > div {
      flex: 1;
      display: flex;
      flex-direction: column;
      align-items: center;
      text-align: center;
      border-right: 1px solid var(--z-border);
      padding: 0 6px;
      min-width: 0;
    }
    .bar > div:last-child {
      border: 0;
    }
    .bar > div.off {
      opacity: 0.55;
    }
    .bic {
      width: 44px;
      height: 44px;
      box-sizing: border-box;
      padding: 9px;
      border-radius: 50%;
      border: 2px solid var(--c);
      color: var(--c);
      box-shadow: 0 0 14px color-mix(in srgb, var(--c) 35%, transparent);
      margin-bottom: 6px;
    }
    .bt {
      font-weight: 600;
    }
    .bar b {
      font-size: 18px;
    }
    .bs {
      color: var(--z-muted);
      font-size: 12px;
    }
    .list {
      display: none;
      list-style: none;
      margin: 10px 0 0;
      padding: 0;
    }
    .list li {
      display: flex;
      justify-content: space-between;
      padding: 7px 2px;
      border-bottom: 1px solid var(--z-border);
    }
    .list small {
      color: var(--z-muted);
    }
    /* The default and alternative house (OPDRACHT-ui-huisplaatje-isometrisch). */
    .nglow,
    .busglow {
      fill: none;
      stroke-width: 15;
      opacity: 0.16;
      stroke-linecap: round;
      stroke-linejoin: round;
    }
    .busglow {
      stroke-width: 19;
    }
    .ncore {
      fill: none;
      stroke-width: 5.5;
      stroke-linecap: round;
      stroke-linejoin: round;
    }
    .buscore {
      fill: none;
      stroke-width: 9;
      stroke-linecap: round;
    }
    .busshine {
      fill: none;
      stroke: #fff;
      stroke-width: 2;
      opacity: 0.55;
    }
    .bead,
    .beadc {
      fill: none;
      stroke-linecap: round;
      stroke-linejoin: round;
      stroke-dasharray: 0.01 30;
      animation: bead 1.4s linear infinite;
    }
    .bead {
      stroke-width: 11;
    }
    .beadc {
      stroke: #fff;
      stroke-width: 6;
    }
    @keyframes bead {
      from {
        stroke-dashoffset: 30;
      }
      to {
        stroke-dashoffset: 0;
      }
    }
    .joint {
      fill: #fff;
      stroke-width: 3;
    }
    .pointer2 {
      fill: none;
      stroke: var(--z-muted);
      stroke-width: 1.4;
      stroke-dasharray: 4 4;
      opacity: 0.8;
    }
    .pdot {
      fill: var(--z-muted);
    }
    .pill rect {
      fill: var(--h-pill);
      stroke-width: 1.6;
    }
    .pill text {
      font: 600 18px var(--z-font);
      fill: var(--z-text);
      text-anchor: middle;
    }
    .nbox {
      position: absolute;
      box-sizing: border-box;
      display: flex;
      flex-direction: column;
      gap: 0.15cqw;
      padding: 0.8cqw 1cqw 0.8cqw 1.3cqw;
      background: var(--h-box);
      border: 1px solid var(--z-border);
      border-radius: 0.9cqw;
      box-shadow: 0 2px 6px rgba(0, 0, 0, 0.08);
      color: var(--z-text);
      font-size: max(11px, 1.05cqw);
      line-height: 1.35;
      overflow: hidden;
    }
    .nbox.accent::before {
      content: "";
      position: absolute;
      left: 0;
      top: 16%;
      bottom: 16%;
      width: max(3px, 0.3cqw);
      border-radius: 3px;
      background: var(--c);
    }
    .nbox.frame {
      border: 2px solid var(--c);
    }
    .nbox.off {
      opacity: 0.6;
    }
    .nbox .cap {
      font-size: max(11px, 0.85cqw);
      font-weight: 600;
      letter-spacing: 0.04em;
      text-transform: uppercase;
      color: var(--z-muted);
    }
    .nbox .big {
      font-size: max(14px, 1.45cqw);
      font-weight: 700;
    }
    .nbox .nl {
      font-weight: 600;
    }
    .nbox .nl .dim,
    .nbox .nl.dim {
      color: var(--z-muted);
      font-weight: 500;
    }
    .nbox.hdr .nl {
      font-size: max(11px, 0.95cqw);
    }
    .lcol,
    .rcol {
      position: absolute;
      display: flex;
      flex-direction: column;
      gap: 0.9cqw;
    }
    .lcol {
      left: 2%;
      top: 3%;
      width: 16.6%;
    }
    .rcol {
      left: 72.2%;
      top: 2%;
      width: 25%;
      gap: 1.6cqw;
    }
    .lcol .nbox,
    .rcol .nbox {
      position: relative;
    }
    .nobat {
      color: var(--z-muted);
      font-style: normal;
      font-weight: 500;
      font-size: 0.85em;
      white-space: nowrap;
    }
    .soon {
      color: var(--z-muted);
      font-weight: 500;
      font-size: 0.92em;
      white-space: nowrap;
    }
    .nbox.fbox {
      left: 72.2%;
      width: 25%;
    }
    .lcol .nbox.fbox {
      left: auto;
      width: auto;
    }
    .nbox.many {
      display: grid;
      grid-template-columns: 1fr 1fr;
      column-gap: 0.8cqw;
    }
    .nbox.many .cap {
      grid-column: 1 / -1;
    }
    .nbox .dl {
      display: flex;
      justify-content: space-between;
      gap: 0.6cqw;
    }
    .nbox .small {
      font-size: max(11px, 0.85cqw);
    }
    .nbox .strong {
      font-size: max(12px, 1.2cqw);
    }
    @container house (max-width: 680px) {
      .stage > svg,
      .boxes {
        display: none;
      }
      /* Without lines and boxes the empty right part of the new houses is not needed. */
      .stage.new img {
        width: 150%;
      }
      .list {
        display: block;
      }
    }
    @container house (max-width: 640px) {
      .bar {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        row-gap: 14px;
      }
      .bar > div {
        border: 0;
        min-width: 0;
      }
    }
  `;
	}
};
R([T({ attribute: !1 })], G.prototype, "now", void 0), R([T({ attribute: !1 })], G.prototype, "view", void 0), R([T({ attribute: !1 })], G.prototype, "uiLang", void 0), R([T()], G.prototype, "locale", void 0), R([T()], G.prototype, "base", void 0), R([T({ attribute: !1 })], G.prototype, "sign", void 0), R([E()], G.prototype, "dom", void 0), R([E()], G.prototype, "measured", void 0), R([E()], G.prototype, "ownUrl", void 0), G = R([r("zephyr-house")], G);
// src/scheme.ts
var mr = 10;
function hr(e) {
	return e >= mr ? "in" : e <= -10 ? "out" : "still";
}
function gr(e, t, n) {
	let r = Sr(t?.devices ?? [], n), i = qn(e, "measured", e.excluded?.active ? e.excluded.power_w ?? 0 : 0), a = r.filter((e) => e.shown && e.kind !== "ev"), o = a.reduce((e, t) => e + (t.power_w ?? 0), 0);
	return {
		solar: i.solar,
		roof: Math.max(0, (e.solar_external_w ?? 0) - (e.solar_external_shed_w ?? 0)),
		shed: (e.solar_sets_w ?? 0) + (e.solar_external_shed_w ?? 0),
		battery: i.battery,
		grid: i.grid,
		house: i.house,
		rest: Math.max(0, i.house - o),
		ev: r.find((e) => e.kind === "ev") ?? null,
		devices: a
	};
}
var _r = class extends w {
	constructor(...e) {
		super(...e), this.uiLang = "en", this.locale = "en";
	}
	tr(e, t = {}) {
		return F(this.uiLang, e, t);
	}
	w(e) {
		return k(e ?? 0, this.locale);
	}
	render() {
		let e = this.now;
		if (!e) return b`<section class="card skeleton"></section>`;
		let t = gr(e, this.view, (e) => this.tr(e)), n = hr(-t.battery), r = hr(t.grid), i = hr(t.solar), a = t.ev?.power_w ?? 0;
		return b`<section class="card" aria-label=${this.tr("house.title")}>
      <h2>${this.tr("house.title")}</h2>
      ${Kn(e) ? b`<p class="scenario">${this.tr("house.measured_shadow")}</p>` : C}
      <div class="scheme">
        <div
          class="n sun ${i === "still" ? "dim" : ""}"
          style="--c:${W.sun}"
        >
          ${this.head("sun", this.tr("house.sun"))}
          <div class="vrow">
            <b class="v">${this.w(t.solar)}</b>
            ${t.roof && t.shed ? b`<span class="s"
                    >${this.tr("house.roof_short")} ${this.w(t.roof)} ·
                    ${this.tr("house.shed_short")} ${this.w(t.shed)}</span
                  >` : C}
          </div>
        </div>
        ${this.link("ls", i, W.sun, t.solar, !0)}
        <div
          class="n grid ${r === "still" ? "dim" : ""}"
          style="--c:${W.grid}"
        >
          ${this.head("grid", this.tr("house.grid"))}
          <b class="v">${this.w(Math.abs(t.grid))}</b>
          <span class="s"
            >${this.tr(r === "out" ? "house.export_t2" : r === "in" ? "house.import_t" : "house.grid_zero")}</span
          >
        </div>
        ${this.link("lg", r, t.grid < 0 ? W.exp : W.grid, Math.abs(t.grid), !1)}
        <div class="n home" style="--c:${W.house}">
          ${this.head("house", this.tr("house.home"))}
          <b class="v">${this.w(t.house)}</b>
          <ul>
            ${t.devices.map((e) => this.device(e))}
            <li>
              <span>${this.tr("house.rest")}</span><b>${this.w(t.rest)}</b>
            </li>
          </ul>
        </div>
        ${this.link("lb", n, W.batt, Math.abs(t.battery), !1, !0)}
        <div
          class="n batt ${n === "still" ? "dim" : ""}"
          style="--c:${W.batt}"
        >
          ${this.head("batt", this.tr("house.battery"))}
          <b class="v">${this.w(Math.abs(t.battery))}</b>
          <span class="s"
            >${this.tr(t.battery > mr ? "house.charging" : t.battery < -10 ? "house.delivering" : "house.idle")}${e.soc === null ? "" : ` · ${j(e.soc, this.locale)}`}</span
          >
          ${e.soc === null ? C : b`<div class="soc">
                  <div
                    style=${`width:${Math.max(0, Math.min(100, e.soc))}%`}
                  ></div>
                </div>`}
          ${this.view?.battery_label ? b`<span class="s small">${this.view.battery_label}</span>` : C}
        </div>
        ${t.ev ? b`${this.link("le", hr(-a), W.ev, a, !0, !0)}
                <div
                  class="n ev ${a < mr ? "dim" : ""}"
                  style="--c:${W.ev}"
                >
                  ${this.head("ev", this.tr("house.ev"))}
                  <b class="v">${this.w(a)}</b>
                </div>` : C}
      </div>
    </section>`;
	}
	head(e, t) {
		return b`<span class="k"
      ><svg viewBox="0 0 24 24" aria-hidden="true">${An(Zn[e])}</svg
      >${t}</span
    >`;
	}
	link(e, t, n, r, i, a = !1) {
		return b`<div
      class="link ${e} ${i ? "vert" : ""} ${t} ${t === "in" === a ? "back" : "fwd"}"
      style="--c:${n}"
      aria-hidden="true"
    >
      <i></i>${t === "still" ? C : b`<span>${this.w(r)}</span>`}
    </div>`;
	}
	device(e) {
		let t = (e) => this.tr(e), n = e.kind === "airco" ? vr(e.hvac) : null, r = lt(this.now?.excluded, e.id) ? b`<i>${this.tr("airco.on_pending")}</i>` : e.meter_note?.kind === "with" ? b`<i
            >${this.tr("house.shared_with", { name: e.meter_note.name })}</i
          >` : e.meter_note?.kind === "shared" ? b`<i>${this.tr("house.shared_meter")}</i>` : b`<b>${this.w(e.power_w)}</b>`;
		return b`<li class=${n === "off" ? "off" : ""}>
      <span
        >${Dr(e, t)}${(e.excluded_w ?? 0) > 0 ? b` <i>${this.tr("house.not_from_battery")}</i>` : C}</span
      >${r}
    </li>`;
	}
	static {
		this.styles = u`
    :host {
      display: block;
    }
    .card {
      background: var(--z-card);
      border: 1px solid var(--z-border);
      border-radius: var(--z-radius, 14px);
      padding: 18px 20px 22px;
      color: var(--z-text);
      font-family: var(--z-font);
    }
    h2 {
      font-family: var(--z-font-head);
      font-size: 18px;
      margin: 0 0 14px;
    }
    .scenario {
      margin: -8px 0 12px;
      font-size: 12px;
      color: var(--z-muted);
    }
    .scheme {
      display: grid;
      grid-template-columns: minmax(0, 1fr) 72px minmax(0, 1.35fr) 72px minmax(
          0,
          1fr
        );
      grid-template-areas:
        ". . sun . ."
        ". . ls . ."
        "grid lg home lb batt"
        ". . le . ."
        ". . ev . .";
      align-items: center;
    }
    .sun {
      grid-area: sun;
    }
    .grid {
      grid-area: grid;
    }
    .home {
      grid-area: home;
    }
    .batt {
      grid-area: batt;
    }
    .ev {
      grid-area: ev;
    }
    .ls {
      grid-area: ls;
    }
    .lg {
      grid-area: lg;
    }
    .lb {
      grid-area: lb;
    }
    .le {
      grid-area: le;
    }
    .n {
      background: var(--z-track);
      background: color-mix(in srgb, var(--z-card) 82%, var(--z-text) 4%);
      border: 1px solid var(--z-border);
      border-left: 3px solid var(--c);
      border-radius: 12px;
      padding: 12px 14px;
      min-width: 0;
    }
    .n.home {
      border: 1px solid var(--c);
      border-left-width: 3px;
    }
    .n.dim {
      opacity: 0.6;
    }
    .k {
      display: flex;
      align-items: center;
      gap: 6px;
      font-size: 11px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: var(--z-muted);
    }
    .k svg {
      width: 15px;
      height: 15px;
      fill: none;
      stroke: var(--c);
      stroke-width: 1.8;
      stroke-linecap: round;
      stroke-linejoin: round;
    }
    .v {
      display: block;
      font-family: var(--z-font-head);
      font-size: 24px;
      font-weight: 600;
      margin-top: 4px;
      font-variant-numeric: tabular-nums;
    }
    .vrow {
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      gap: 10px;
      flex-wrap: wrap;
    }
    .s {
      display: block;
      font-size: 12.5px;
      color: var(--z-muted);
    }
    .s.small {
      font-size: 11.5px;
      margin-top: 6px;
    }
    .soc {
      height: 6px;
      border-radius: 3px;
      background: var(--z-border);
      margin-top: 8px;
      overflow: hidden;
    }
    .soc > div {
      height: 100%;
      background: var(--c);
    }
    ul {
      list-style: none;
      margin: 10px 0 0;
      padding: 0;
    }
    li {
      display: flex;
      justify-content: space-between;
      gap: 10px;
      font-size: 13px;
      padding: 5px 0;
      border-top: 1px solid var(--z-border);
    }
    li > span {
      min-width: 0;
    }
    li i {
      font-style: normal;
      font-size: 11.5px;
      color: var(--z-muted);
    }
    li b {
      font-weight: 600;
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
    }
    li.off {
      color: var(--z-muted);
    }
    /* Lines: a bar in the colour of the flow, moving towards where the power goes. */
    .link {
      position: relative;
      height: 26px;
      display: flex;
      align-items: center;
      justify-content: center;
    }
    .link.vert {
      height: 46px;
    }
    .link i {
      position: absolute;
      left: 0;
      right: 0;
      top: 50%;
      height: 3px;
      transform: translateY(-50%);
      background: repeating-linear-gradient(
        90deg,
        var(--c) 0 10px,
        transparent 10px 16px
      );
      background-size: 16px 100%;
      animation: flow 0.9s linear infinite;
    }
    .link.vert i {
      left: 50%;
      right: auto;
      top: 0;
      bottom: 0;
      width: 3px;
      height: auto;
      transform: translateX(-50%);
      background: repeating-linear-gradient(
        180deg,
        var(--c) 0 10px,
        transparent 10px 16px
      );
      background-size: 100% 16px;
      animation-name: flowv;
    }
    .link.back i {
      animation-direction: reverse;
    }
    .link.still i {
      animation: none;
      background: repeating-linear-gradient(
        90deg,
        var(--z-border) 0 4px,
        transparent 4px 9px
      );
    }
    .link.vert.still i {
      background: repeating-linear-gradient(
        180deg,
        var(--z-border) 0 4px,
        transparent 4px 9px
      );
    }
    .link span {
      position: relative;
      font-size: 11.5px;
      background: var(--z-card);
      border: 1px solid var(--z-border);
      border-radius: 10px;
      padding: 1px 7px;
      color: var(--c);
      white-space: nowrap;
    }
    @keyframes flow {
      to {
        background-position: 16px 0;
      }
    }
    @keyframes flowv {
      to {
        background-position: 0 16px;
      }
    }
    @media (prefers-reduced-motion: reduce) {
      .link i {
        animation: none;
      }
    }
    /* Narrow: sun and grid above the house, battery and charger below; all lines vertical. */
    @media (max-width: 640px) {
      .scheme {
        grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
        grid-template-areas:
          "sun grid"
          "ls lg"
          "home home"
          "lb le"
          "batt ev";
        align-items: stretch;
      }
      .link:not(.vert) {
        height: 40px;
      }
      .link:not(.vert) i {
        left: 50%;
        right: auto;
        top: 0;
        bottom: 0;
        width: 3px;
        height: auto;
        transform: translateX(-50%);
        background: repeating-linear-gradient(
          180deg,
          var(--c) 0 10px,
          transparent 10px 16px
        );
        background-size: 100% 16px;
        animation-name: flowv;
      }
    }
  `;
	}
};
R([T({ attribute: !1 })], _r.prototype, "now", void 0), R([T({ attribute: !1 })], _r.prototype, "view", void 0), R([T({ attribute: !1 })], _r.prototype, "uiLang", void 0), R([T()], _r.prototype, "locale", void 0), _r = R([r("zephyr-scheme")], _r);
// src/stroom.ts
function vr(e) {
	return e ? e.mode === "off" || e.action === "off" ? "off" : e.action === "heating" || e.action === "preheating" ? "heating" : e.action === "cooling" ? "cooling" : e.action === "idle" ? "idle" : e.mode === "heat" ? "heating" : e.mode === "cool" ? "cooling" : "on" : null;
}
function yr(e, t) {
	let n = [], r = /* @__PURE__ */ new Set();
	for (let i of e) {
		if (r.has(i.id)) continue;
		let a = (i.shared_with ?? []).filter((e) => !r.has(e));
		if (!a.length) {
			n.push(i);
			continue;
		}
		let o = [i, ...e.filter((e) => a.includes(e.id))];
		o.forEach((e) => r.add(e.id));
		let { lead: s, rest: c } = br(o.map((e) => Dr(e, t)));
		n.push({
			...i,
			name: s + c.join(" + "),
			shown: o.some((e) => e.shown),
			units: o.map((e, t) => ({
				name: c[t],
				state: vr(e.hvac)
			}))
		});
	}
	return n;
}
function br(e) {
	let t = e.map((e) => e.split(" ")), n = 0;
	for (; t.every((e) => e.length > n + 1 && e[n] === t[0][n]);) n++;
	return {
		lead: n ? `${t[0].slice(0, n).join(" ")} ` : "",
		rest: t.map((e) => e.slice(n).join(" "))
	};
}
function xr(e, t, n) {
	let r = /* @__PURE__ */ new Set([
		e.id,
		...e.shared_with ?? [],
		...e.power_shared_with ?? []
	]), i = t.filter((e) => r.has(e.id));
	if (i.length < 2) return {
		kind: "w",
		w: e.power_w
	};
	let a = i.map((e) => vr(e.hvac));
	if (a.some((e) => e === null)) return i[0].id === e.id ? {
		kind: "w",
		w: e.power_w
	} : { kind: "shared" };
	let o = i.filter((e, t) => a[t] !== "off"), s = o[0] ?? i[0];
	if (s.id === e.id) return {
		kind: "w",
		w: e.power_w
	};
	if (o.some((t) => t.id === e.id)) {
		let { rest: t } = br([Dr(s, n), Dr(e, n)]);
		return {
			kind: "with",
			name: t[0]
		};
	}
	return {
		kind: "w",
		w: 0
	};
}
function Sr(e, t) {
	return e.map((n) => {
		if (!n.shared_with?.length && !n.power_shared_with?.length) return n;
		let r = xr(n, e, t);
		return r.kind === "w" ? {
			...n,
			power_w: r.w
		} : {
			...n,
			power_w: 0,
			meter_note: r
		};
	});
}
function Cr(e, t) {
	return Sr(e, t).map((t, n) => e[n].shared_with?.length ? e[n] : t);
}
function wr(e, t, n) {
	let r = e.power_shared_with ?? [], i = t.filter((e) => r.includes(e.id)).map((e) => Dr(e, n)), { rest: a } = br([Dr(e, n), ...i]);
	return a.slice(1);
}
function Tr(e) {
	let t = /* @__PURE__ */ new Set(), n = null;
	for (let r of e) {
		if (r.today_excluded_kwh === void 0) continue;
		let e = [r.id, ...r.shared_with ?? []].sort().join("|");
		t.has(e) || (t.add(e), r.today_excluded_kwh !== null && (n = (n ?? 0) + r.today_excluded_kwh));
	}
	return n;
}
function Er(e) {
	return !!e && /^[a-z_]+\.[a-z0-9_]+$/.test(e);
}
function Dr(e, t, n) {
	return Er(e.name) ? n?.(e.name) ?? e.name : e.name == null && e.kind === "other" && (e.excluded_w !== void 0 || e.today_excluded_kwh !== void 0) ? t("aircos.kind_text_other") : e.name ?? t(`stroom.kind_${e.kind}`);
}
function Or(e, t) {
	let n = e.filter((e) => e.shown).map((e) => ({
		id: e.id,
		device: e,
		kwh: e.today_kwh
	})).sort((e, t) => (t.kwh ?? -1) - (e.kwh ?? -1));
	return t !== null && n.push({
		id: "rest",
		device: null,
		kwh: t
	}), n;
}
function kr(e, t, n) {
	let r = "", i = !1;
	for (let [a, o] of e) o === null ? i = !1 : (r += `${i ? "L" : "M"}${t(a).toFixed(1)},${n(o).toFixed(1)}`, i = !0);
	return r;
}
function Ar(e, t) {
	let n = Math.round(e);
	return `${n > 0 ? "+" : n < 0 ? "−" : ""}${Math.abs(n).toLocaleString(t)} W`;
}
function jr(e) {
	let t = 200;
	for (let [, n, r] of e) n !== null && (t = Math.max(t, Math.abs(n - r)));
	return Math.ceil(t / 100) * 100;
}
var Mr = .8;
function Nr(e) {
	if (!e) return "none";
	let [t, n, r, i] = e;
	return t < 30 ? "idle" : n / t >= .8 ? "good" : r >= i ? "import" : "export";
}
var Pr = [
	["solar", [
		["solar_house", "house"],
		["solar_battery", "battery"],
		["solar_grid", "grid"]
	]],
	["grid", [["grid_house", "house"], ["grid_battery", "battery"]]],
	["battery", [["battery_house", "house"], ["battery_grid", "grid"]]]
], K = class extends w {
	constructor(...e) {
		super(...e), this.allDevices = !1, this.uiLang = "en", this.locale = "en", this.timeZone = "UTC", this.base = "", this.friendly = (e) => {
			let t = this.states?.[e]?.attributes.friendly_name;
			return typeof t == "string" && t ? t : void 0;
		};
	}
	tr(e, t = {}) {
		return F(this.uiLang, e, t);
	}
	render() {
		let e = this.view, t = e?.picture, n = t && t.width && t.height ? t.width / t.height : 1800 / 1150, r = e?.house_style === "schema" && !t, i = e ? this.renderRoutes(e.today) : b`<section class="card skeleton"></section>`, a = e && (e.devices?.length || e.airco_set) ? this.renderDevices(e) : C, o = e?.regulation ? this.renderRegulation(e.regulation, e.live) : C, s = e ? this.renderZero(e) : C;
		return r ? b`<div class="layout scheme">
        <div class="scol">
          <zephyr-scheme
            .now=${this.now}
            .view=${e}
            .uiLang=${this.uiLang}
            .locale=${this.locale}
          ></zephyr-scheme>
          <div class="o4">${o}</div>
        </div>
        <div class="scol">
          <div class="o2">${i}</div>
          <div class="o3">${a}</div>
          <div class="o5">${s}</div>
        </div>
      </div>` : b`<div class="layout" style=${`--house-ar:${n.toFixed(4)}`}>
      <zephyr-house
        .sign=${this.sign}
        .now=${this.now}
        .view=${e}
        .uiLang=${this.uiLang}
        .locale=${this.locale}
        .base=${this.base}
      ></zephyr-house>
      ${i} ${a} ${o} ${s}
    </div>`;
	}
	renderZero(e) {
		let t = e.zero, n = t?.score ?? null, r = n !== null && n >= .8;
		return b`<section class="card" aria-labelledby="zr-title">
      <div>
        <h2 id="zr-title">${this.tr("stroom.zero_title")}</h2>
        <p class="sub">
          ${this.tr("stroom.zero_sub", { band: t?.band_w ?? 50 })}
        </p>
      </div>
      ${n === null ? b`<p class="empty">
              ${this.tr(e.live ? "stroom.zero_empty" : "stroom.zero_shadow")}
            </p>` : b`<div class="row">
              <span class="big">${j(n * 100, this.locale)}</span>
              <span class=${r ? "pill good" : "pill warn"}
                >${this.tr(r ? "stroom.zero_good" : "stroom.zero_low", { goal: j(Mr * 100, this.locale) })}</span
              >
            </div>`}
      ${t ? this.strip(t) : C}
      <div class="legend">
        <span
          ><i class="k good"></i
          >${this.tr("stroom.zero_in", { band: t?.band_w ?? 50 })}</span
        >
        <span><i class="k import"></i>${this.tr("stroom.zero_import")}</span>
        <span><i class="k export"></i>${this.tr("stroom.zero_export")}</span>
        <span><i class="k idle"></i>${this.tr("stroom.zero_idle")}</span>
      </div>
      ${t && n !== null ? b`<div class="facts">
              <span
                ><span class="k-l">${this.tr("stroom.zero_imported")}</span
                ><b>${A(t.import_kwh, this.locale, 2)}</b></span
              >
              <span
                ><span class="k-l">${this.tr("stroom.zero_exported")}</span
                ><b>${A(t.export_kwh, this.locale, 2)}</b></span
              >
              <span
                ><span class="k-l">${this.tr("stroom.zero_mean")}</span
                ><b>${k(t.mean_dev_w ?? 0, this.locale)}</b></span
              >
            </div>` : C}
    </section>`;
	}
	strip(e) {
		let t = 360 / (e.buckets.length || 288), n = e.buckets.map((e, n) => {
			let r = Nr(e);
			return r === "none" ? C : x`<rect x=${(n * t).toFixed(2)} y="2" width=${(t + .3).toFixed(2)} height="22" class=${`c ${r}`}></rect>`;
		});
		return b`<svg
      class="strip"
      viewBox="0 0 360 40"
      role="img"
      aria-label=${this.tr("stroom.zero_strip")}
    >
      <rect x="0" y="2" width="360" height="22" class="frame-bg"></rect>
      ${n}
      <rect x="0" y="2" width="360" height="22" rx="3" class="frame"></rect>
      ${[
			0,
			6,
			12,
			18,
			24
		].map((e) => x`<text x=${Math.min(358, Math.max(1, e * 15))} y="37" text-anchor=${e === 0 ? "start" : e === 24 ? "end" : "middle"}>${String(e).padStart(2, "0")}:00</text>`)}
    </svg>`;
	}
	renderRoutes(e) {
		let t = Math.max(.5, ...Object.values(e.routes)), n = e.last_quarter ? new Date(new Date(e.last_quarter).getTime() + 9e5).toLocaleTimeString(this.locale, {
			hour: "2-digit",
			minute: "2-digit",
			timeZone: this.timeZone
		}) : null;
		return b`<section class="card tight" aria-labelledby="rt-title">
      <div>
        <h2 id="rt-title">${this.tr("stroom.routes_title")}</h2>
        <p class="sub">
          ${n ? this.tr("stroom.routes_sub", { until: n }) : this.tr("stroom.routes_none")}
        </p>
      </div>
      ${Pr.map(([n, r]) => b`<div class="grp">${this.tr(`stroom.src_${n}`)}</div>
            ${r.map(([r, i]) => b`<div class="route">
                  <span>→ ${this.tr(`stroom.to_${i}`)}</span>
                  <div class="bar">
                    <div
                      class=${`fill ${n}`}
                      style=${`width:${Math.min(100, e.routes[r] / t * 100)}%`}
                    ></div>
                  </div>
                  <span class="num">${A(e.routes[r], this.locale)}</span>
                </div>`)}`)}
      <div class="facts">
        ${e.self_use === null ? C : b`<span
                ><span class="k-l">${this.tr("stroom.self_use")}</span
                ><b>${j(e.self_use * 100, this.locale)}</b></span
              >`}
        ${e.own_source === null ? C : b`<span
                ><span class="k-l">${this.tr("stroom.own_source")}</span
                ><b>${j(e.own_source * 100, this.locale)}</b></span
              >`}
        ${e.grid_battery_price === null ? C : b`<span
                ><span class="k-l">${this.tr("stroom.grid_battery_price")}</span
                ><b>${O(e.grid_battery_price, this.locale)}/kWh</b></span
              >`}
      </div>
    </section>`;
	}
	renderRegulation(e, t) {
		let n = typeof window < "u" && window.matchMedia?.("(max-width: 600px)").matches, r = n ? 360 : 760, i = n ? 50 : 52, a = r - 8, o = e.window_s, s = (e) => i + (e + o) / o * (a - i), c = jr(e.samples), l = (e) => 69 - Math.max(-c, Math.min(c, e)) / c * 55, u = 0, d = 0;
		for (let [, , , t, n] of e.samples) u = Math.min(u, t, n ?? 0), d = Math.max(d, t, n ?? 0);
		let f = Math.max(500, Math.ceil((d - u) / 250) * 250), p = Math.floor(u / 250) * 250, m = (e) => 248 - (e - p) / f * 90, h = kr(e.samples.map(([e, t, n]) => [e, t === null ? null : t - n]), s, l), g = kr(e.samples.map(([e, , , t]) => [e, t]), s, m), ee = kr(e.samples.map(([e, , , , t]) => [e, t]), s, m), te = [], _ = null;
		e.samples.forEach(([t, , , , , n], r) => {
			let i = r === e.samples.length - 1;
			!n && _ === null && (_ = t), (n || i) && _ !== null && (te.push(x`<rect x=${s(_)} y=${14} width=${Math.max(1, s(t) - s(_))} height=${234} class="idle"></rect>`), _ = null);
		});
		let ne = [
			p,
			p + f / 2,
			p + f
		], re = this.tr("stroom.reg_title");
		return b`<section class="card" aria-labelledby="rg-title">
      <div>
        <h2 id="rg-title">${re}</h2>
        <p class="sub">${this.tr("stroom.reg_sub")}</p>
      </div>
      ${e.samples.length < 2 ? b`<p class="empty">${this.tr("stroom.reg_empty")}</p>` : b`<svg
                class="reg"
                viewBox="0 0 ${r} ${270}"
                role="img"
                aria-label=${re}
              >
                ${te}
                <rect
                  x=${i}
                  y=${l(e.band_w)}
                  width=${a - i}
                  height=${l(-e.band_w) - l(e.band_w)}
                  class="band"
                ></rect>
                <line
                  x1=${i}
                  x2=${a}
                  y1=${l(0)}
                  y2=${l(0)}
                  class="axis"
                ></line>
                ${[
			c,
			0,
			-c
		].map((e) => x`<text x=${i - 6} y=${l(e) + 3} text-anchor="end">${Ar(e, this.locale)}</text>`)}
                <text x=${i} y=${11} class="cap">
                  ${this.tr("stroom.reg_p1")}
                </text>
                <path d=${h} class="dev"></path>
                ${ne.map((e) => x`<line x1=${i} x2=${a} y1=${m(e)} y2=${m(e)} class="grid"></line>
                  <text x=${i - 6} y=${m(e) + 3} text-anchor="end">${Ar(e, this.locale)}</text>`)}
                <text x=${i} y=${153} class="cap">
                  ${this.tr("stroom.reg_battery")}
                </text>
                <path d=${g} class="sp"></path>
                <path d=${ee} class="bat"></path>
                ${[
			[-o, this.tr("stroom.reg_ago", { m: Math.round(o / 60) })],
			[-o / 2, this.tr("stroom.reg_ago", { m: Math.round(o / 120) })],
			[0, this.tr("stroom.reg_now")]
		].map(([e, t]) => x`<text x=${s(e)} y=${264} text-anchor=${e === 0 ? "end" : e === -o ? "start" : "middle"}>${t}</text>`)}
              </svg>
              <div class="legend">
                <span><i class="k dev"></i>${this.tr("stroom.reg_dev")}</span>
                <span><i class="k band"></i>±${e.band_w} W</span>
                <span><i class="k sp"></i>${this.tr("stroom.reg_sp")}</span>
                <span><i class="k bat"></i>${this.tr("stroom.reg_bat")}</span>
                <span
                  ><i class="k idle"></i
                  >${this.tr(t ? "stroom.reg_idle" : "stroom.reg_shadow")}</span
                >
              </div>
              <div class="facts">
                <span
                  ><span class="k-l">${this.tr("stroom.reg_recovery")}</span
                  ><b
                    >${e.recovery_s === null ? "–" : this.tr("stroom.reg_seconds", { s: e.recovery_s.toLocaleString(this.locale) })}</b
                  ></span
                >
                <span
                  ><span class="k-l">${this.tr("stroom.reg_follow")}</span
                  ><b
                    >${e.follow_w === null ? "–" : k(e.follow_w, this.locale)}</b
                  ></span
                >
                <span
                  ><span class="k-l">${this.tr("stroom.reg_peaks")}</span
                  ><b>${e.peaks}</b></span
                >
                ${this.idleSmall()}
              </div>`}
    </section>`;
	}
	idleSmall() {
		let e = this.now?.idle_small_24h;
		if (!e || !e.times) return C;
		let t = Math.round(e.seconds / 60), n = t >= 60 ? this.tr("stroom.hm", {
			h: Math.floor(t / 60),
			m: t % 60
		}) : this.tr("stroom.min", { n: t });
		return b`<span
      ><span class="k-l">${this.tr("stroom.idle_small")}</span
      ><b
        >${this.tr("stroom.idle_small_v", {
			d: n,
			kwh: A(e.kwh, this.locale, 2),
			n: e.times
		})}</b
      ></span
    >`;
	}
	renderUnits(e) {
		return b`<div class="units">
      <span>${this.tr("stroom.one_meter")}</span>
      ${e.map((e) => b`<span
            ><i class=${e.state && e.state !== "off" ? "dot on" : "dot"}></i
            >${e.state ? this.tr(`stroom.unit_${e.state}`, { name: e.name }) : e.name}</span
          >`)}
    </div>`;
	}
	renderDevices(e) {
		let t = (e) => this.tr(e), n = Or(yr(Cr(e.devices ?? [], t), t), e.rest_today_kwh ?? null), r = n.length > 8, i = r && !this.allDevices ? [...n.filter((e) => e.device).slice(0, 6), ...n.filter((e) => !e.device)] : n, a = Math.max(.5, ...n.map((e) => e.kwh ?? 0)), o = e.today.airco, s = Tr(e.devices ?? []), c = [...new Set((e.devices ?? []).filter((e) => e.kind === "airco").flatMap((e) => e.blocked_modes ?? []))];
		return b`<section class="card tight" aria-labelledby="dv-title">
      <div>
        <h2 id="dv-title">${this.tr("stroom.devices_title")}</h2>
        <p class="sub">${this.tr("stroom.devices_sub")}</p>
      </div>
      ${i.map((n) => b`<div class="route dev">
              <span class="dname"
                ><span
                  class="nm"
                  title=${n.device ? Dr(n.device, t, this.friendly) : C}
                  >${n.device ? Dr(n.device, t, this.friendly) : this.tr("stroom.rest")}</span
                >${n.device && lt(this.now?.excluded, n.device.id) ? b` <i
                        class="soon"
                        title=${this.tr("airco.pending_more")}
                        >${this.tr("airco.on")}</i
                      >` : C}${n.device?.meter_note?.kind === "with" ? b` <span class="live"
                        >${this.tr("house.shared_with", { name: n.device.meter_note.name })}</span
                      >` : n.device && n.device.power_w !== null && n.device.power_w >= 10 ? b` <span class="live"
                          >${k(n.device.power_w, this.locale)}</span
                        >` : C}</span
              >
              <div class="bar">
                <div
                  class=${n.device ? "fill house" : "fill grid"}
                  style=${`width:${Math.min(100, (n.kwh ?? 0) / a * 100)}%`}
                ></div>
              </div>
              <span
                class=${n.device?.today_complete === !1 ? "num dim" : "num"}
                title=${n.device?.today_complete === !1 ? this.tr("stroom.incomplete_tip") : C}
                >${n.kwh === null ? "–" : A(n.kwh, this.locale)}${n.device?.today_complete === !1 ? b`<small> ${this.tr("stroom.incomplete")}</small>` : C}</span
              >
            </div>
            ${n.device?.units ? this.renderUnits(n.device.units) : C}
            ${!n.device?.units && n.device?.power_shared_with?.length ? b`<div class="units">
                    <span
                      >${this.tr("stroom.outdoor_note", { names: wr(n.device, e.devices ?? [], t).join(", ") })}</span
                    >
                  </div>` : C}`)}
      ${r ? b`<button
              class="more"
              @click=${() => this.allDevices = !this.allDevices}
            >
              ${this.allDevices ? this.tr("stroom.devices_less") : this.tr("stroom.devices_all", { n: n.length - 1 })}
            </button>` : C}
      <div class="facts">
        ${o ? b`<span
                ><span class="k-l"
                  >${this.tr((e.devices ?? []).filter((e) => e.today_excluded_kwh !== void 0).length > 1 ? "stroom.airco_not_battery_many" : "stroom.airco_not_battery")}</span
                ><b
                  >${s === null ? "" : `${A(s, this.locale)} · `}${this.tr("stroom.airco_fed_line", {
			solar: A(o.solar_kwh, this.locale),
			grid: A(o.grid_kwh, this.locale)
		})}${o.grid_cost === null ? "" : ` · ${O(o.grid_cost, this.locale)}`}</b
                >${c.length ? b`<small class="k-l"
                        >${this.tr("stroom.airco_blocked_at", { modes: c.map((e) => this.tr(`settings.options.${e}`).toLowerCase()).join(", ") })}</small
                      >` : C}</span
              >` : C}
        <span
          ><span class="k-l">${this.tr("stroom.house_total")}</span
          ><b>${A(e.today.house_kwh, this.locale)}</b></span
        >
      </div>
      ${(e.devices ?? []).some((e) => e.kind !== "airco") ? C : b`<p class="muted small">${this.tr("stroom.devices_hint")}</p>`}
    </section>`;
	}
	static {
		this.styles = u`
    :host {
      display: block;
      container-type: inline-size;
      color: var(--z-text);
      font-family: var(--z-font);
    }
    .layout {
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
      gap: 16px;
      align-items: start;
    }
    .scol {
      display: flex;
      flex-direction: column;
      gap: 16px;
      min-width: 0;
    }
    .scol > div {
      display: contents;
    }
    .card {
      background: var(--z-card);
      border: 1px solid var(--z-border);
      border-radius: 16px;
      padding: 20px 24px;
      min-width: 0;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    .wide {
      grid-column: 1 / -1;
    }
    .reg {
      width: 100%;
      max-width: 1000px;
      display: block;
    }
    .reg text {
      font-size: 10px;
      fill: var(--z-muted);
      font-family: var(--z-font);
    }
    .reg .cap {
      font-size: 10.5px;
    }
    .reg .band,
    .k.band {
      fill: var(--z-good-bg);
      background: var(--z-good-bg);
    }
    .reg .idle {
      fill: var(--z-track);
      opacity: 0.45;
    }
    .reg .axis,
    .reg .grid {
      stroke: var(--z-border);
    }
    .reg path {
      fill: none;
      stroke-width: 1.8;
      stroke-linejoin: round;
    }
    .reg .dev {
      stroke: var(--z-bar);
    }
    .reg .sp {
      stroke: var(--z-charge);
      stroke-dasharray: 5 3;
    }
    .reg .bat {
      stroke: var(--z-deliver);
    }
    .k.dev {
      background: var(--z-bar);
    }
    .k.sp {
      background: var(--z-charge);
    }
    .k.bat {
      background: var(--z-deliver);
    }
    .skeleton {
      min-height: 220px;
    }
    h2 {
      margin: 0;
      font-family: var(--z-font-head);
      font-size: 18px;
    }
    .sub,
    .empty,
    .muted {
      margin: 2px 0 0;
      color: var(--z-muted);
      font-size: 13px;
    }
    .row {
      display: flex;
      gap: 14px;
      align-items: baseline;
      flex-wrap: wrap;
    }
    .big {
      font-family: var(--z-font-head);
      font-size: 40px;
      font-weight: 600;
      line-height: 1;
    }
    .pill {
      border-radius: 99px;
      padding: 2px 10px;
      font-size: 12px;
      font-weight: 600;
    }
    .pill.good {
      background: var(--z-good-bg);
      color: var(--z-good-text);
    }
    .pill.warn {
      background: var(--z-warn-bg);
      color: var(--z-warn-text);
    }
    .strip {
      width: 100%;
      max-width: 520px;
      display: block;
    }
    .strip text {
      font-size: 9.5px;
      fill: var(--z-muted);
      font-family: var(--z-font);
    }
    .frame-bg {
      fill: var(--z-bg);
    }
    .frame {
      fill: none;
      stroke: var(--z-border);
    }
    .c.good,
    .k.good {
      fill: var(--z-bar);
      background: var(--z-bar);
      opacity: 0.6;
    }
    .c.import,
    .k.import {
      fill: var(--z-deliver);
      background: var(--z-deliver);
    }
    .c.export,
    .k.export {
      fill: var(--z-export);
      background: var(--z-export);
    }
    .c.idle,
    .k.idle {
      fill: var(--z-track);
      background: var(--z-track);
    }
    .legend {
      display: flex;
      gap: 6px 14px;
      flex-wrap: wrap;
      font-size: 12px;
      color: var(--z-muted);
    }
    .legend .k {
      display: inline-block;
      width: 12px;
      height: 8px;
      border-radius: 2px;
      margin-right: 5px;
    }
    .facts {
      display: flex;
      gap: 8px 22px;
      flex-wrap: wrap;
      margin-top: 4px;
    }
    .facts > span {
      display: flex;
      flex-direction: column;
    }
    .k-l {
      color: var(--z-muted);
      font-size: 12px;
    }
    .grp {
      font-size: 11.5px;
      color: var(--z-muted);
      text-transform: uppercase;
      letter-spacing: 0.04em;
      margin-top: 4px;
    }
    .route {
      display: grid;
      grid-template-columns: 90px minmax(0, 1fr) 70px;
      gap: 8px;
      align-items: center;
      font-size: 13.5px;
    }
    .bar {
      height: 12px;
      border-radius: 6px;
      background: var(--z-track);
      overflow: hidden;
    }
    .fill {
      height: 100%;
      border-radius: 6px;
    }
    .fill.solar {
      background: var(--z-solar);
    }
    .fill.grid {
      background: var(--z-bar);
    }
    .fill.house {
      background: var(--z-charge);
    }
    .route.dev {
      grid-template-columns: minmax(0, 190px) minmax(0, 1fr) 70px;
    }
    /* OPDRACHT-naam-apparaten-wijzigen §4: a long name is cut off, never under the bar. */
    .dname {
      display: flex;
      align-items: center;
      gap: 4px;
      min-width: 0;
    }
    .dname .nm {
      min-width: 0;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .dname .live,
    .dname .soon {
      flex: none;
    }
    @media (max-width: 520px) {
      .route.dev {
        grid-template-columns: minmax(0, 1fr) 70px;
      }
      .route.dev .dname {
        grid-column: 1 / -1;
      }
    }
    /* A shared meter: one row, and underneath per unit its climate state. */
    .units {
      display: flex;
      flex-wrap: wrap;
      gap: 2px 12px;
      margin: -3px 0 2px;
      font-size: 11px;
      color: var(--z-muted);
    }
    .units .dot {
      display: inline-block;
      width: 6px;
      height: 6px;
      margin-right: 5px;
      border-radius: 50%;
      background: var(--z-muted);
      opacity: 0.5;
      vertical-align: 1px;
    }
    .units .dot.on {
      background: var(--z-charge);
      opacity: 1;
    }
    /* Energie per route and Verbruikers vandaag: tight, so they line up with the house (28-11). */
    .card.tight {
      gap: 5px;
      padding: 16px 20px;
    }
    .tight h2 {
      font-size: 17px;
    }
    .tight .sub {
      font-size: 12px;
      margin-bottom: 4px;
    }
    .tight .route {
      font-size: 13px;
      line-height: 1.25;
    }
    .tight .bar {
      height: 8px;
    }
    .tight .grp {
      margin-top: 6px;
      font-size: 11px;
    }
    .tight .facts {
      margin-top: 6px;
      gap: 4px 20px;
    }
    .tight .more {
      padding: 2px 0;
      font-size: 13px;
    }
    .soon {
      color: var(--z-muted);
      font-weight: 500;
    }
    .live {
      color: var(--z-charge);
      font-size: 12px;
      font-weight: 600;
    }
    .small {
      font-size: 12px;
    }
    .fill.battery {
      background: var(--z-deliver);
    }
    .more {
      align-self: flex-start;
      background: none;
      border: 0;
      padding: 4px 0;
      color: var(--z-charge);
      font: inherit;
      cursor: pointer;
    }
    .num {
      text-align: right;
      font-variant-numeric: tabular-nums;
    }
    .num.dim {
      color: var(--z-muted);
    }
    .num small,
    .facts small {
      font-size: 11px;
      color: var(--z-muted);
      margin-left: 4px;
    }
    @container (min-width: 1200px) {
      /* Wide panel: picture on the left (as high as the screen allows), today's cards next to it. */
      .layout {
        grid-template-columns:
          minmax(0, calc((100vh - 300px) * var(--house-ar, 1.3878) + 30px))
          minmax(360px, 1fr);
        grid-template-rows: auto 1fr;
        align-items: stretch;
      }
      /* Scheme (no picture): no aspect ratio to keep, the left part simply wider. */
      .layout.scheme {
        grid-template-columns: minmax(0, 1.6fr) minmax(360px, 1fr);
        grid-template-rows: auto;
        align-items: start;
      }
      zephyr-house {
        grid-column: 1;
        grid-row: 1 / span 2;
        /* The bar stays right under the picture, however long the cards next to it are. */
        align-self: start;
      }
    }
    @media (max-width: 900px) {
      .layout {
        grid-template-columns: minmax(0, 1fr);
      }
      /* One column: the scheme, then today's cards, the regulation, the zero score. */
      .layout.scheme {
        display: flex;
        flex-direction: column;
      }
      .layout.scheme .scol {
        display: contents;
      }
      .layout.scheme .o2 > *,
      .layout.scheme .o3 > * {
        order: 2;
      }
      .layout.scheme .o4 > * {
        order: 4;
      }
      .layout.scheme .o5 > * {
        order: 5;
      }
    }
    @media (max-width: 600px) {
      .card {
        padding: 16px;
      }
      .reg.narrow text {
        font-size: 9.5px;
      }
      .big {
        font-size: 34px;
      }
    }
  `;
	}
};
R([T({ attribute: !1 })], K.prototype, "now", void 0), R([T({ attribute: !1 })], K.prototype, "view", void 0), R([E()], K.prototype, "allDevices", void 0), R([T({ attribute: !1 })], K.prototype, "uiLang", void 0), R([T()], K.prototype, "locale", void 0), R([T()], K.prototype, "timeZone", void 0), R([T()], K.prototype, "base", void 0), R([T({ attribute: !1 })], K.prototype, "sign", void 0), R([T({ attribute: !1 })], K.prototype, "states", void 0), K = R([r("zephyr-stroom")], K);
// src/house-editor.ts
var Fr = 1800, Ir = {
	roof: W.sun,
	shed_solar: W.sun,
	battery: W.batt,
	grid: W.grid,
	ev: W.batt,
	home: W.house,
	attic: W.house,
	first: W.house,
	ground: W.house,
	shed: W.batt
};
async function Lr(e) {
	let t = await createImageBitmap(e), n = Math.min(1, Fr / t.width), r = Math.round(t.width * n), i = Math.round(t.height * n), a = document.createElement("canvas");
	a.width = r, a.height = i, a.getContext("2d")?.drawImage(t, 0, 0, r, i);
	let o = await new Promise((e, t) => a.toBlob((n) => n ? e(n) : t(/* @__PURE__ */ Error("canvas")), "image/webp", .85)), s = new Uint8Array(await o.arrayBuffer()), c = "";
	for (let e = 0; e < s.length; e += 32768) c += String.fromCharCode(...s.subarray(e, e + 32768));
	return {
		data: btoa(c),
		width: r,
		height: i
	};
}
function Rr(e, t, n) {
	let r = n ? tr.indexOf(n) + 1 : 0;
	for (let n = 0; n < tr.length; n++) {
		let i = tr[(r + n) % tr.length];
		if (!t.includes(i) && !e[i]?.point) return i;
	}
	return null;
}
var zr = b`<svg viewBox="0 0 200 110">
  <g fill="none" stroke-width="2">
    <path d="M100 30 V42" stroke="var(--h-sun)" />
    <path d="M58 70 H80" stroke="var(--h-grid)" />
    <path d="M142 70 H120" stroke="var(--h-batt)" />
  </g>
  <g fill="var(--z-card)" stroke-width="1.5">
    <rect x="78" y="10" width="44" height="20" rx="4" stroke="var(--h-sun)" />
    <rect x="14" y="58" width="44" height="24" rx="4" stroke="var(--h-grid)" />
    <rect x="80" y="42" width="40" height="56" rx="4" stroke="var(--h-house)" />
    <rect x="142" y="56" width="44" height="28" rx="4" stroke="var(--h-batt)" />
  </g>
</svg>`, q = class extends w {
	constructor(...e) {
		super(...e), this.picture = null, this.canEdit = !1, this.uiLang = "en", this.base = "", this.draft = null, this.selected = null, this.busy = !1, this.error = null, this.url = null, this.signed = -1, this.onFile = async (e) => {
			let t = e.target, n = t.files?.[0];
			if (t.value = "", n && this.call) {
				this.busy = !0, this.error = null;
				try {
					let e = await Lr(n);
					await this.call({
						type: "zephyr/house/picture/upload",
						...e
					}), this.draft = null, this.selected = Rr(this.picture?.items ?? {}, this.picture?.hidden ?? [], null), await this.changed?.();
				} catch (e) {
					this.error = e?.message ?? String(e);
				} finally {
					this.busy = !1;
				}
			}
		};
	}
	tr(e, t = {}) {
		return F(this.uiLang, e, t);
	}
	label(e) {
		return [
			"attic",
			"first",
			"ground",
			"shed"
		].includes(e) ? this.tr(`settings.floors.${e}`) : this.tr(`house.${e}`);
	}
	get current() {
		let e = this.picture;
		return this.draft ?? {
			custom: !!e?.custom,
			style: e?.style ?? "default",
			items: e?.items ?? {},
			hidden: e?.hidden ?? []
		};
	}
	willUpdate() {
		let e = this.picture;
		e?.has_image && this.sign && e.version !== this.signed && (this.signed = e.version, this.sign(`/api/zephyr/house_picture?v=${e.version}`).then((e) => this.url = e, () => this.signed = -1));
	}
	render() {
		let e = this.picture, t = this.current, n = this.canEdit && !this.busy;
		return b`<h3>${this.tr("picture.title")}</h3>
      <div class="choice" role="radiogroup">
        ${["default", "alt"].map((e) => {
			let r = t.style === "alt" ? "alt" : "default", i = !t.custom && t.style !== "schema" && r === e, a = `house-${e === "alt" ? 2 : 3}.webp`;
			return b`<button
            type="button"
            role="radio"
            aria-checked=${i}
            class=${i ? "opt on" : "opt"}
            ?disabled=${!n}
            @click=${() => this.patch({
				custom: !1,
				style: e
			})}
          >
            <span
              class="thumb"
              style=${`background-image:url(${this.base}/${a})`}
            ></span>
            <b>${this.tr(`picture.${e}`)}</b>
            <small>${this.tr(`picture.${e}_sub`)}</small>
          </button>`;
		})}
        <button
          type="button"
          role="radio"
          aria-checked=${t.custom}
          class=${t.custom ? "opt on" : "opt"}
          ?disabled=${!n}
          @click=${() => e?.has_image ? this.patch({ custom: !0 }) : this.pickFile()}
        >
          <span
            class="thumb up"
            style=${e?.has_image && this.url ? `background-image:url(${this.url})` : ""}
            >${e?.has_image ? "" : "+"}</span
          >
          <b>${this.tr("picture.own")}</b>
          <small>${this.tr("picture.own_sub")}</small>
        </button>
        <button
          type="button"
          role="radio"
          aria-checked=${!t.custom && t.style === "schema"}
          class=${!t.custom && t.style === "schema" ? "opt on" : "opt"}
          ?disabled=${!n}
          @click=${() => this.patch({
			custom: !1,
			style: "schema"
		})}
        >
          <span class="thumb scheme" aria-hidden="true">${zr}</span>
          <b>${this.tr("picture.schema")}</b>
          <small>${this.tr("picture.schema_sub")}</small>
        </button>
      </div>
      ${!t.custom && t.style === "alt" ? b`<p class="muted">${this.tr("picture.alt_note")}</p>` : C}
      ${!t.custom && t.style === "schema" ? b`<p class="muted">${this.tr("picture.schema_note")}</p>` : C}
      <p class="muted">${this.tr("picture.note")}</p>
      ${this.busy ? b`<p class="muted" role="status">${this.tr("picture.uploading")}</p>` : C}
      ${this.error ? b`<p class="err" role="alert">${this.tr("picture.error", { msg: this.error })}</p>` : C}
      <input
        type="file"
        accept="image/jpeg,image/png,image/webp"
        hidden
        @change=${this.onFile}
      />
      ${t.custom && e?.has_image ? this.renderPlacing(e, t, n) : C}
      ${this.draft && this.canEdit ? b`<div class="row">
              <button
                type="button"
                class="primary"
                ?disabled=${this.busy}
                @click=${() => void this.save()}
              >
                ${this.tr("settings.save")}
              </button>
              <button
                type="button"
                class="ghost"
                @click=${() => (this.draft = null, this.selected = null)}
              >
                ${this.tr("settings.discard")}
              </button>
            </div>` : C}`;
	}
	renderPlacing(e, t, n) {
		let r = e.width || 1600, i = e.height || 1200, a = this.selected, o = a && t.items[a]?.box && !t.items[a]?.point ? "point" : "box", s = tr.filter((e) => !t.hidden.includes(e) && t.items[e]?.box);
		return b`<p class="hint">
        ${a ? this.tr(`picture.step_${o}`, { item: this.label(a) }) : this.tr("picture.pick")}
      </p>
      <div
        class=${n && a ? "stage active" : "stage"}
        style=${`aspect-ratio:${r}/${i}`}
        @click=${(e) => n && this.tap(e)}
      >
        ${this.url ? b`<img src=${this.url} alt="" draggable="false" />` : C}
        <svg viewBox="0 0 ${r} ${i}" aria-hidden="true">
          ${s.map((e) => {
			let n = t.items[e];
			if (!n?.box || !n.point) return C;
			let a = ar(n.box, n.point, r, i), o = a[a.length - 1];
			return x`<path d=${`M${a.map((e) => e.join(" ")).join(" L")}`} style=${`stroke:${Ir[e]}`} stroke-width=${r / 300} fill="none"></path>
              <circle cx=${o[0]} cy=${o[1]} r=${r / 150} style=${`fill:${Ir[e]}`}></circle>`;
		})}
        </svg>
        ${s.map((e) => {
			let [n, r] = t.items[e]?.box ?? [0, 0];
			return b`<span
            class=${e === a ? "tag sel" : "tag"}
            style=${`left:${Math.min(n, 1 - ir) * 100}%;top:${r * 100}%;width:${ir * 100}%;--c:${Ir[e]}`}
            >${this.label(e)}</span
          >`;
		})}
      </div>
      <div class="chips">
        ${tr.map((e) => {
			let r = t.hidden.includes(e), i = !!t.items[e]?.point;
			return b`<button
            type="button"
            class=${[
				"chip",
				e === a ? "sel" : "",
				i ? "done" : "",
				r ? "hid" : ""
			].join(" ")}
            ?disabled=${!n}
            title=${r ? this.tr("picture.hidden") : i ? "" : this.tr("picture.unplaced")}
            @click=${() => this.selected = e === a ? null : e}
          >
            ${i && !r ? "✓ " : ""}${this.label(e)}
          </button>`;
		})}
      </div>
      <div class="row">
        ${a ? b`<button
                  type="button"
                  ?disabled=${!n}
                  @click=${() => this.toggleHidden(a)}
                >
                  ${t.hidden.includes(a) ? this.tr("picture.show") : this.tr("picture.hide")}
                </button>
                <button
                  type="button"
                  ?disabled=${!n}
                  @click=${() => this.place(a, {})}
                >
                  ${this.tr("picture.reset")}
                </button>` : C}
        <button
          type="button"
          class="ghost"
          ?disabled=${!n}
          @click=${() => this.pickFile()}
        >
          ${this.tr("picture.replace")}
        </button>
        <button
          type="button"
          class="ghost"
          ?disabled=${!n}
          @click=${() => void this.removePicture()}
        >
          ${this.tr("picture.delete")}
        </button>
      </div>`;
	}
	patch(e) {
		this.draft = {
			...this.current,
			...e
		};
	}
	place(e, t) {
		this.patch({ items: {
			...this.current.items,
			[e]: t
		} });
	}
	toggleHidden(e) {
		let t = this.current.hidden;
		this.patch({ hidden: t.includes(e) ? t.filter((t) => t !== e) : [...t, e] });
	}
	tap(e) {
		let t = this.selected;
		if (!t) return;
		let n = e.currentTarget.getBoundingClientRect(), r = [Math.round((e.clientX - n.left) / n.width * 1e3) / 1e3, Math.round((e.clientY - n.top) / n.height * 1e3) / 1e3], i = this.current.items[t] ?? {};
		!i.box || i.point ? this.place(t, { box: r }) : (this.place(t, {
			box: i.box,
			point: r
		}), this.selected = Rr(this.current.items, this.current.hidden, t));
	}
	pickFile() {
		this.renderRoot.querySelector("input[type=file]")?.click();
	}
	async save() {
		let e = this.draft;
		if (e && this.call) {
			this.busy = !0;
			try {
				await this.call({
					type: "zephyr/house/picture",
					custom: e.custom,
					style: e.style,
					items: e.items,
					hidden: e.hidden
				}), this.draft = null, this.selected = null, await this.changed?.();
			} catch (e) {
				this.error = e?.message ?? String(e);
			} finally {
				this.busy = !1;
			}
		}
	}
	async removePicture() {
		if (this.call) {
			this.busy = !0;
			try {
				await this.call({ type: "zephyr/house/picture/delete" }), this.draft = null, this.selected = null, this.url = null, await this.changed?.();
			} finally {
				this.busy = !1;
			}
		}
	}
	static {
		this.styles = u`
    :host {
      display: block;
      margin: 8px 0 20px;
    }
    h3 {
      font-size: 15px;
      font-weight: 600;
      margin: 0 0 8px;
    }
    .muted,
    .hint {
      color: var(--z-muted);
      font-size: 13px;
      margin: 8px 0;
    }
    .hint {
      color: var(--z-text);
    }
    .err {
      color: var(--z-danger, #c62828);
      font-size: 13px;
    }
    .choice {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 10px;
    }
    @media (max-width: 700px) {
      .choice {
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }
    }
    .choice .opt {
      display: flex;
      flex-direction: column;
      align-items: flex-start;
      gap: 2px;
      padding: 8px;
      border-radius: 12px;
      text-align: left;
      background: var(--z-bg);
    }
    .choice .opt.on {
      border: 2px solid var(--z-charge);
      padding: 7px;
      background: var(--z-info-bg);
      color: var(--z-text);
    }
    .choice .opt b {
      font-size: 14px;
    }
    .choice .opt small {
      color: var(--z-muted);
      font-size: 12px;
    }
    .thumb {
      align-self: stretch;
      height: 110px;
      margin-bottom: 4px;
      border-radius: 8px;
      background: var(--z-track) 30% 58% / 165% no-repeat;
    }
    .thumb.old {
      background-size: cover;
    }
    .thumb.scheme {
      display: block;
      background: var(--z-bg);
    }
    .thumb.scheme svg {
      width: 100%;
      height: 100%;
    }
    .thumb.up {
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 28px;
      color: var(--z-muted);
      border: 1px dashed var(--z-border);
      background-size: cover;
    }
    .row,
    .chips {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }
    .row {
      margin-top: 12px;
    }
    button {
      font: inherit;
      font-size: 13px;
      padding: 7px 12px;
      border-radius: 10px;
      border: 1px solid var(--z-border);
      background: var(--z-card);
      color: var(--z-text);
      cursor: pointer;
    }
    button:disabled {
      opacity: 0.6;
      cursor: not-allowed;
    }
    button.on,
    button.primary {
      background: var(--z-text);
      color: var(--z-card);
      border-color: var(--z-text);
    }
    button.ghost {
      border-color: transparent;
      text-decoration: underline;
    }
    .chip {
      padding: 4px 10px;
      border-radius: 999px;
    }
    .chip.done {
      border-color: #2e9e6a;
    }
    .chip.sel {
      outline: 2px solid #3b82f6;
    }
    .chip.hid {
      text-decoration: line-through;
      opacity: 0.6;
    }
    .stage {
      position: relative;
      width: 100%;
      max-width: 760px;
      border-radius: 12px;
      overflow: hidden;
      background: #0f1d27;
      margin: 8px 0 12px;
      user-select: none;
    }
    .stage.active {
      cursor: crosshair;
    }
    .stage img {
      display: block;
      width: 100%;
      height: 100%;
    }
    .stage svg {
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
      pointer-events: none;
    }
    .tag {
      position: absolute;
      box-sizing: border-box;
      padding: 4px 8px;
      font-size: 12px;
      color: #fff;
      background: rgba(12, 26, 36, 0.9);
      border: 2px solid var(--c);
      border-radius: 8px;
      pointer-events: none;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .tag.sel {
      box-shadow: 0 0 0 2px #3b82f6;
    }
  `;
	}
};
R([T({ attribute: !1 })], q.prototype, "picture", void 0), R([T({ attribute: !1 })], q.prototype, "canEdit", void 0), R([T({ attribute: !1 })], q.prototype, "uiLang", void 0), R([T({ attribute: !1 })], q.prototype, "call", void 0), R([T({ attribute: !1 })], q.prototype, "sign", void 0), R([T({ attribute: !1 })], q.prototype, "changed", void 0), R([T()], q.prototype, "base", void 0), R([E()], q.prototype, "draft", void 0), R([E()], q.prototype, "selected", void 0), R([E()], q.prototype, "busy", void 0), R([E()], q.prototype, "error", void 0), R([E()], q.prototype, "url", void 0), q = R([r("zephyr-house-editor")], q);
// node_modules/lit-html/directive-helpers.js
var { I: Br } = Ue, Vr = (e) => e.strings === void 0, Hr = {}, Ur = (e, t = Hr) => e._$AH = t, Wr = En(class extends Dn {
	constructor(e) {
		if (super(e), e.type !== Tn.PROPERTY && e.type !== Tn.ATTRIBUTE && e.type !== Tn.BOOLEAN_ATTRIBUTE) throw Error("The `live` directive is not allowed on child or event bindings");
		if (!Vr(e)) throw Error("`live` bindings can only contain a single expression");
	}
	render(e) {
		return e;
	}
	update(e, [t]) {
		if (t === S || t === C) return t;
		let n = e.element, r = e.name;
		if (e.type === Tn.PROPERTY) {
			if (t === n[r]) return S;
		} else if (e.type === Tn.BOOLEAN_ATTRIBUTE) {
			if (!!t === n.hasAttribute(r)) return S;
		} else if (e.type === Tn.ATTRIBUTE && n.getAttribute(r) === t + "") return S;
		return Ur(e), t;
	}
});
// src/pick.ts
function Gr(e, t) {
	let n = (e) => e.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase(), r = n(t).split(/\s+/).filter(Boolean);
	return r.length ? e.filter((e) => r.every((t) => n(e.label).includes(t))) : e;
}
function Kr(e, t, n = []) {
	let r = e.filter((e) => n.includes(e.value)), i = e.filter((e) => !n.includes(e.value));
	if (t.trim()) {
		let e = Gr([...r, ...i], t);
		return e.length ? [{
			title: "hits",
			options: e
		}] : [];
	}
	let a = i.filter((e) => e.popular), o = [];
	return r.length && o.push({
		title: "pinned",
		options: r
	}), a.length && o.push({
		title: "popular",
		options: a
	}), o.push({
		title: "all",
		options: i
	}), o;
}
var J = class extends w {
	constructor(...e) {
		super(...e), this.options = [], this.pinned = [], this.value = null, this.placeholder = "", this.titles = {}, this.disabled = !1, this.label = "", this.open = !1, this.query = "", this.active = 0;
	}
	flat() {
		return Kr(this.options, this.query, this.pinned).flatMap((e) => e.options);
	}
	choose(e) {
		e && (this.open = !1, this.query = "", e.value !== this.value && this.dispatchEvent(new CustomEvent("pick", { detail: e.value })));
	}
	onKey(e) {
		let t = this.flat();
		if (e.key === "ArrowDown" || e.key === "ArrowUp") {
			if (e.preventDefault(), !this.open) {
				this.open = !0;
				return;
			}
			let n = e.key === "ArrowDown" ? 1 : -1;
			this.active = Math.max(0, Math.min(t.length - 1, this.active + n)), this.updateComplete.then(() => this.renderRoot.querySelector(".o.hl")?.scrollIntoView({ block: "nearest" }));
		} else e.key === "Enter" ? (e.preventDefault(), this.open ? this.choose(t[this.active]) : this.open = !0) : e.key === "Escape" && (this.open = !1, this.query = "");
	}
	render() {
		let e = this.options.find((e) => e.value === this.value), t = this.open ? Kr(this.options, this.query, this.pinned) : [], n = 0;
		return b`<div class="box">
        <input
          type="text"
          role="combobox"
          aria-expanded=${this.open ? "true" : "false"}
          aria-label=${this.label}
          .value=${this.open ? this.query : e?.label ?? ""}
          placeholder=${this.open ? e?.label ?? this.placeholder : this.placeholder}
          ?disabled=${this.disabled}
          @focus=${() => {
			this.open = !0, this.active = 0;
		}}
          @click=${() => this.open = !0}
          @input=${(e) => {
			this.query = e.target.value, this.open = !0, this.active = 0;
		}}
          @keydown=${(e) => this.onKey(e)}
          @blur=${() => setTimeout(() => this.open = !1, 150)}
        />
        <span class="arrow" aria-hidden="true">▾</span>
      </div>
      ${this.open ? b`<div class="dd" role="listbox">
              ${t.length ? t.map((e) => b`${this.titles[e.title] ? b`<div class="g">
                                ${this.titles[e.title].replace("{n}", String(e.options.length))}
                              </div>` : C}
                        ${e.options.map((e) => {
			let t = n++;
			return b`<div
                            class=${t === this.active ? "o hl" : "o"}
                            role="option"
                            aria-selected=${e.value === this.value ? "true" : "false"}
                            @mousedown=${(t) => {
				t.preventDefault(), this.choose(e);
			}}
                            @mouseenter=${() => this.active = t}
                          >
                            <span>${e.label}</span
                            >${e.meta ? b`<small>${e.meta}</small>` : C}
                          </div>`;
		})}`) : b`<div class="none">${this.titles.none ?? "–"}</div>`}
            </div>` : C}`;
	}
	static {
		this.styles = u`
    :host {
      display: block;
      position: relative;
      min-width: 260px;
      font-size: 14px;
    }
    .box {
      position: relative;
    }
    input {
      box-sizing: border-box;
      width: 100%;
      font: inherit;
      color: var(--z-text, inherit);
      background: var(--z-input-bg, rgba(0, 0, 0, 0.25));
      border: 1px solid var(--z-border, rgba(255, 255, 255, 0.12));
      border-radius: 8px;
      padding: 8px 30px 8px 10px;
    }
    input:focus {
      outline: none;
      border-color: var(--z-accent, #5b7fb3);
    }
    .arrow {
      position: absolute;
      right: 10px;
      top: 50%;
      transform: translateY(-50%);
      color: var(--z-muted, #8b948f);
      pointer-events: none;
      font-size: 11px;
    }
    .dd {
      position: absolute;
      z-index: 20;
      left: 0;
      right: 0;
      margin-top: 4px;
      max-height: 320px;
      overflow-y: auto;
      background: var(--z-card, #1a1e1c);
      border: 1px solid var(--z-border, rgba(255, 255, 255, 0.12));
      border-radius: 8px;
      box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
    }
    .g {
      padding: 8px 10px 2px;
      font-size: 10.5px;
      letter-spacing: 0.06em;
      text-transform: uppercase;
      color: var(--z-muted, #8b948f);
    }
    .o {
      display: flex;
      justify-content: space-between;
      gap: 12px;
      padding: 5px 10px;
      font-size: 13.5px;
      cursor: pointer;
    }
    .o.hl {
      background: rgba(91, 127, 179, 0.22);
    }
    .o[aria-selected="true"] span {
      font-weight: 600;
    }
    .o small {
      color: var(--z-muted, #8b948f);
      white-space: nowrap;
    }
    .none {
      padding: 8px 10px;
      color: var(--z-muted, #8b948f);
    }
  `;
	}
};
R([T({ attribute: !1 })], J.prototype, "options", void 0), R([T({ attribute: !1 })], J.prototype, "pinned", void 0), R([T()], J.prototype, "value", void 0), R([T()], J.prototype, "placeholder", void 0), R([T({ attribute: !1 })], J.prototype, "titles", void 0), R([T({ type: Boolean })], J.prototype, "disabled", void 0), R([T()], J.prototype, "label", void 0), R([E()], J.prototype, "open", void 0), R([E()], J.prototype, "query", void 0), R([E()], J.prototype, "active", void 0), J = R([r("zephyr-pick")], J);
// src/aircos-edit.ts
var qr = [
	"heat",
	"cool",
	"dry",
	"fan_only",
	"heat_cool",
	"auto"
];
function Jr(e) {
	return e.kind === "airco" && !!e.climate_entity;
}
function Yr(e, t) {
	let n = new Set(e.excluded_modes);
	n.has(t) ? n.delete(t) : n.add(t);
	let r = qr.filter((e) => n.has(e));
	return {
		excluded_modes: r,
		not_from_battery: r.length > 0
	};
}
var Xr = [
	"heat_pump",
	"airco",
	"ev",
	"quooker",
	"other"
];
function Zr(e) {
	let t = /^(\d{4})-(\d{2})/.exec(e);
	if (!t) return null;
	let n = Number(t[1]), r = Number(t[2]);
	if (r === 12 || r <= 2) {
		let e = r === 12 ? n : n - 1;
		return {
			season: "winter",
			year: `${e}/${String(e + 1).slice(2)}`
		};
	}
	return {
		season: r <= 5 ? "spring" : r <= 8 ? "summer" : "autumn",
		year: String(n)
	};
}
var Qr = {
	default: 16,
	min: 10,
	max: 22
}, $r = {
	default: 22,
	min: 18,
	max: 28
};
function ei(e) {
	return e.map((e) => ({
		id: e.id,
		name: e.name ?? "",
		energy_entity: e.energy_entity ?? "",
		power_entity: e.power_entity ?? "",
		voltage_entity: e.voltage_entity ?? "",
		climate_entity: e.climate_entity ?? "",
		floor: e.floor ?? "",
		kind: e.kind ?? "airco",
		not_from_battery: e.not_from_battery ?? (e.kind ?? "airco") === "airco",
		excluded_modes: e.excluded_modes ?? ((e.not_from_battery ?? !0) && (e.kind ?? "airco") === "airco" ? ["heat"] : []),
		extra_energy: (e.energy_entities ?? []).slice(1),
		temperature: !!e.temperature,
		heating_limit_c: e.heating_limit_c === void 0 || e.heating_limit_c === Qr.default ? "" : String(e.heating_limit_c),
		cooling_limit_c: e.cooling_limit_c === void 0 || e.cooling_limit_c === $r.default ? "" : String(e.cooling_limit_c),
		outdoor_entity: e.outdoor_entity ?? ""
	}));
}
function ti(e = "airco") {
	return {
		id: "",
		name: "",
		energy_entity: "",
		power_entity: "",
		voltage_entity: "",
		climate_entity: "",
		floor: "",
		...ni(e),
		extra_energy: [],
		heating_limit_c: "",
		cooling_limit_c: "",
		outdoor_entity: ""
	};
}
function ni(e) {
	return {
		kind: e,
		not_from_battery: e === "airco" || e === "ev",
		excluded_modes: e === "airco" ? ["heat"] : [],
		temperature: e === "heat_pump"
	};
}
function ri(e) {
	return e.map((e, t) => t).sort((t, n) => Xr.indexOf(e[t].kind) - Xr.indexOf(e[n].kind) || t - n);
}
function ii(e) {
	if (!e.heating_limit_c.trim()) return Qr.default;
	let t = Number(e.heating_limit_c.replace(",", "."));
	return Number.isFinite(t) && t >= Qr.min && t <= Qr.max ? t : null;
}
function ai(e) {
	if (!e.cooling_limit_c.trim()) return $r.default;
	let t = Number(e.cooling_limit_c.replace(",", "."));
	return Number.isFinite(t) && t >= $r.min && t <= $r.max ? t : null;
}
var oi = /* @__PURE__ */ new Set(["W", "kW"]), si = /* @__PURE__ */ new Set(["A", "mA"]);
function ci(e, t = null) {
	return typeof e == "string" && oi.has(e) ? "power" : typeof e == "string" && si.has(e) ? "current" : e == null && (t === "power" || t === "current") ? t : null;
}
function li(e, t) {
	if (!e.power_entity) return null;
	let n = t?.[e.power_entity]?.attributes;
	return n ? ci(n.unit_of_measurement, n.device_class) ?? "bad" : null;
}
function ui(e, t) {
	let n = {};
	return e.forEach((e, r) => {
		e.energy_entity || (n[`${r}.energy_entity`] = "required"), li(e, t) === "bad" && (n[`${r}.power_entity`] = "bad_unit"), e.temperature && ii(e) === null && (n[`${r}.heating_limit_c`] = "heating_limit"), e.temperature && ai(e) === null && (n[`${r}.cooling_limit_c`] = "cooling_limit");
	}), n;
}
function di(e, t) {
	return e.map((e) => {
		let n = li(e, t) === "current";
		return {
			...e.id ? { id: e.id } : {},
			name: e.name.trim(),
			energy_entity: e.energy_entity,
			power_entity: e.power_entity || null,
			voltage_entity: n && e.voltage_entity || null,
			climate_entity: e.kind === "airco" && e.climate_entity || null,
			floor: e.floor || null,
			kind: e.kind,
			not_from_battery: Jr(e) ? e.excluded_modes.length > 0 : e.not_from_battery,
			...e.kind === "airco" ? { excluded_modes: e.excluded_modes } : {},
			energy_entities: [e.energy_entity, ...e.extra_energy.filter((t) => t && t !== e.energy_entity)],
			temperature: e.temperature,
			heating_limit_c: ii(e) ?? Qr.default,
			...e.kind === "airco" ? { cooling_limit_c: ai(e) ?? $r.default } : {},
			outdoor_entity: e.outdoor_entity || null
		};
	});
}
function fi(e, t) {
	return JSON.stringify(e) !== JSON.stringify(t);
}
function pi(e, t = []) {
	let n = new Map(t.map((e, t) => [e, t]));
	return [...e].sort((e, t) => {
		let r = n.get(e.id) ?? Infinity, i = n.get(t.id) ?? Infinity;
		return r === i ? 0 : r - i;
	});
}
function mi(e, t, n, r) {
	return e && e.trim() ? e.trim() : n > 1 ? `${r} ${t + 1}` : r;
}
function hi(e) {
	return e.map((t, n) => {
		let r = e.map((e, t) => ({
			o: e,
			j: t
		})).filter(({ o: e, j: r }) => r !== n && (t.energy_entity && e.energy_entity === t.energy_entity || t.power_entity && e.power_entity === t.power_entity)).map(({ j: e }) => e);
		return {
			mates: r,
			counterDiffers: r.some((n) => e[n].energy_entity !== t.energy_entity && e[n].power_entity === t.power_entity)
		};
	});
}
// src/settings-edit.ts
function gi(e, t) {
	let n = e.trim().replace(/\s/g, "");
	if (!n || (n = (new Intl.NumberFormat(t).format(1.5).includes(",") ? "," : ".") == "," ? n.replace(/\.(?=\d{3}(\D|$))/g, "").replace(",", ".") : n.replace(/,(?=\d{3}(\D|$))/g, ""), !/^[-+]?\d*\.?\d+$/.test(n))) return null;
	let r = Number(n);
	return Number.isFinite(r) ? r : null;
}
function _i(e, t, n) {
	return e ? Object.entries(e).filter(([e, r]) => e.startsWith(`${t}.`) && (!n || r.attributes?.device_class === n)).map(([e, t]) => ({
		id: e,
		name: String(t.attributes?.friendly_name ?? e)
	})).sort((e, t) => e.name.localeCompare(t.name) || e.id.localeCompare(t.id)) : [];
}
function vi(e, t) {
	let n = e.trim();
	if (!n) return null;
	let r = t.find((e) => e.id === n);
	if (r) return r.id;
	let i = /\(([a-z0-9_]+\.[a-z0-9_]+)\)$/.exec(n);
	if (i && t.some((e) => e.id === i[1])) return i[1];
	let a = t.filter((e) => e.name.toLowerCase() === n.toLowerCase());
	return a.length === 1 ? a[0].id : null;
}
function yi(e) {
	return e.name === e.id ? e.id : `${e.name} (${e.id})`;
}
function bi(e, t) {
	return Array.isArray(e) && Array.isArray(t) ? e.length === t.length && e.every((e, n) => e === t[n]) : (e ?? null) === (t ?? null);
}
function xi(e, t, n) {
	let r = e.includes(t) ? e.filter((e) => e !== t) : [...e, t];
	return n.filter((e) => r.includes(e));
}
function Si(e, t) {
	return e < 90 ? `${Math.round(e)} s` : `${new Intl.NumberFormat(t, { maximumFractionDigits: 1 }).format(e / 60)} min`;
}
function Ci(e, t, n = 8) {
	let r = t.toLowerCase().split(/[\s()]+/).filter(Boolean);
	if (!r.length) return e.slice(0, n);
	let i = [];
	for (let t of e) {
		let e = t.name.toLowerCase(), n = t.id.toLowerCase();
		if (!r.every((t) => e.includes(t) || n.includes(t))) continue;
		let a = r[0], o = e.startsWith(a) ? 0 : RegExp(`(^|[\\s._-])${a.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}`).test(`${e} ${n}`) ? 1 : 2;
		i.push([o, t]);
	}
	return i.sort((e, t) => e[0] - t[0] || e[1].name.localeCompare(t[1].name)).slice(0, n).map(([, e]) => e);
}
function wi(e, t) {
	let n = /^([a-z_]+)\.[a-z0-9_]+$/.exec(e.trim());
	return n && n[1] !== t ? n[1] : null;
}
// src/settings.ts
var Ti = Symbol("reset");
function Ei(e, t) {
	if (!e.show_if) return !0;
	let n = t(e.show_if.key);
	return e.show_if.values.includes("*") ? Array.isArray(n) ? n.length > 0 : n != null && n !== "" : typeof n == "string" && e.show_if.values.includes(n);
}
var Di = [
	"p1_l1_entity",
	"p1_l2_entity",
	"p1_l3_entity",
	"p1_l1_export_entity",
	"p1_l2_export_entity",
	"p1_l3_export_entity"
], Oi = ["curtail_switch_off"], ki = ["target_grid_deliver", "target_grid_charge"];
function Ai(e) {
	let t = Math.round(e);
	return t > 0 ? {
		key: "import",
		w: t
	} : t < 0 ? {
		key: "export",
		w: -t
	} : {
		key: "zero",
		w: 0
	};
}
function ji(e, t) {
	return t || e != null && e > 2.5;
}
function Mi(e, t = 100) {
	return Number.isFinite(e) && e > 0 && e < t;
}
function Ni(e, t) {
	let n = Number(e), r = Number(t);
	return Pi(e) && Pi(t) && Number.isFinite(n) && Number.isFinite(r) && n > r;
}
var Pi = (e) => e != null && e !== "", Fi = [
	"preferred_set",
	"swap_kwh",
	"all_sets_active",
	"equal_power"
];
function Ii(e) {
	return [
		"main_fuse",
		"fuse_margin",
		"group_fuse"
	].includes(e) || /^p1_l[123]_(current|voltage)_entity$/.test(e);
}
function Li(e, t, n) {
	return (Fi.includes(e) || Ii(e)) && t < 2 && !n;
}
function Ri(e, t, n) {
	return (e === "equal_power" || e === "all_sets_active") && typeof t == "string" && t !== "" && n === !0;
}
function zi(e, t) {
	if (e.kind !== "entity" && e.kind !== "entities") return !1;
	let n = (e) => Array.isArray(e) ? e.length > 0 : typeof e == "string" && e !== "";
	return n(e.value) || n(t);
}
function Bi(e) {
	return !!e && "saldering_until" in e && e.saldering_until === null;
}
function Vi(e) {
	let t = [];
	for (let n of e) n.section && !t.includes(n.section) && t.push(n.section);
	return t;
}
var Hi = [
	"solar_start_power",
	"solar_start_window",
	"solar_stop_delay",
	"solar_min_on"
];
function Ui(e, t) {
	return Object.fromEntries(Object.entries(e).filter(([e]) => t(e)));
}
function Wi(e) {
	for (let t of e?.groups ?? []) for (let e of t.fields) if (e.key === "price_entity") return e.status?.replaced ?? null;
	return null;
}
function Gi(e) {
	if (!e.readable) return {
		key: e.reason ?? "not_supported_yet",
		tone: "muted",
		pick: !1
	};
	switch (e.status) {
		case "bare": return {
			key: "bare",
			tone: "good",
			pick: !0
		};
		case "vat":
		case "markup":
		case "cents": return {
			key: e.status,
			tone: "bad",
			pick: !1
		};
		case "different": return {
			key: "different",
			tone: "warn",
			pick: !0
		};
		default: return {
			key: "unknown",
			tone: "muted",
			pick: !0
		};
	}
}
function Y(e, t, n) {
	let r = typeof t == "number" && t < 1 ? Math.min(5, Math.max(0, Math.ceil(-Math.log10(t) - 1e-9))) : t === "any" ? 5 : 0;
	return new Intl.NumberFormat(n, {
		minimumFractionDigits: 0,
		maximumFractionDigits: r
	}).format(e);
}
function Ki(e, t) {
	return e.tariff && (t == null || t === "") && e.in_use !== void 0 && e.in_use !== null ? e.in_use : t;
}
function qi(e, t) {
	return !!(e.tariff && e.table) && (t == null || t === "") && e.in_use !== void 0 && e.in_use !== null;
}
var X = class extends w {
	constructor(...e) {
		super(...e), this.uiLang = "en", this.locale = "en", this.friendlyName = () => void 0, this.group = 0, this.openGroup = null, this.sources = null, this.otherSource = !1, this.sourcesOpen = !1, this.sourcePicked = !1, this.editingSet = null, this.openedFor = null, this.tip = null, this.sectionOf = {}, this.draft = {}, this.switchedFrom = null, this.errors = {}, this.busy = !1, this.saved = null, this.restarting = !1, this.reloading = !1, this.base = "", this.houseDraft = null, this.nameEditing = /* @__PURE__ */ new Set(), this.confirmRemove = null, this.vacUntil = null, this.aircoDraft = null, this.aircoBusy = !1, this.aircoErrors = {}, this.aircoNote = null, this.weatherDraft = null, this.shared = [], this.sharedNames = () => "", this.invDraft = null, this.invBusy = !1, this.invErrors = {}, this.invNote = null, this.domainErrors = {}, this.pickFor = null, this.pickQuery = "", this.pickIndex = 0;
	}
	applyOpenGroup(e) {
		if ((e.has("openGroup") || e.has("view")) && this.openGroup && this.view && this.openedFor !== this.openGroup) {
			let [e, t] = this.openGroup.split(":"), n = this.view.groups.findIndex((t) => t.key === e);
			n >= 0 && (this.group = n, t && (this.sectionOf = {
				...this.sectionOf,
				[e]: t
			}), this.openedFor = this.openGroup);
		}
	}
	willUpdate(e) {
		e.has("view") && e.get("view") !== void 0 && (this.restarting = !1, this.aircoNote = null), this.applyOpenGroup(e);
	}
	get editable() {
		return !!(this.view?.can_edit && this.save && !this.reloading);
	}
	shown(e) {
		if (!(e.key in this.draft)) return e.value ?? (e.key === "tariff_country" || e.key === "tariff_region" ? e.auto_value ?? null : e.value);
		let t = this.draft[e.key];
		return t === Ti ? e.default : t;
	}
	isModified(e) {
		if (e.kind === "entity" || e.kind === "entities") return !1;
		if (!(e.key in this.draft)) return e.modified;
		let t = this.draft[e.key];
		return t !== Ti && !bi(t, e.default) && (!e.optional || t !== null && t !== "");
	}
	tableSupplier() {
		let e = this.supplier();
		return e !== "own" && e !== "fixed";
	}
	tableKnows(e) {
		return !!this.view?.tariffs_own_kept && e.tariff && this.tableSupplier() && this.supplier() === this.view?.supplier && e.table?.value !== null && e.table?.value !== void 0;
	}
	shownTariff(e) {
		return this.tableKnows(e) && !(e.key in this.draft) ? null : this.shown(e);
	}
	toOwnTariffs(e, t) {
		if (!this.tableKnows(e) || bi(t, e.in_use)) return !1;
		let n = this.fieldByKey("tariff_supplier")?.choices?.find((e) => e.value === this.view?.supplier)?.label ?? this.view?.supplier ?? "", r = {
			...this.draft,
			tariff_supplier: "own"
		};
		for (let t of this.view?.groups.flatMap((e) => e.fields) ?? []) {
			if (!t.tariff || t.key === e.key || !this.tableKnows(t)) continue;
			let n = t.value;
			(n == null || n === "") && t.in_use != null && (r[t.key] = t.in_use);
		}
		return r[e.key] = t, this.draft = r, this.switchedFrom = n, !0;
	}
	change(e, t) {
		if (e.tariff && this.toOwnTariffs(e, t)) return;
		e.key === "tariff_supplier" && (this.switchedFrom = null);
		let { [e.key]: n, ...r } = this.errors;
		if (this.errors = r, e.reload) {
			let { [e.key]: n, ...r } = this.draft;
			this.draft = bi(t, e.value) ? r : {
				...r,
				[e.key]: t
			};
		} else bi(t, e.value) || this.send({ [e.key]: t }, [], e.key);
	}
	reset(e) {
		e.reload ? this.draft = {
			...this.draft,
			[e.key]: Ti
		} : this.send({}, [e.key], e.key);
	}
	showErrorSection(e) {
		for (let t of e) {
			let e = this.fieldByKey(t), n = this.view?.groups.find((e) => e.fields.some((e) => e.key === t));
			if (e?.section && n) {
				this.sectionOf = {
					...this.sectionOf,
					[n.key]: e.section
				};
				return;
			}
		}
	}
	localError(e, t) {
		this.errors = {
			...this.errors,
			[e.key]: t
		}, this.requestUpdate();
	}
	async send(e, t, n) {
		if (!this.save || this.busy) return !1;
		this.busy = !0;
		try {
			let r = await this.save(e, t);
			return r.ok ? (n && (this.saved = n, window.clearTimeout(this.savedTimer), this.savedTimer = window.setTimeout(() => this.saved = null, 2500)), !0) : (this.errors = {
				...this.errors,
				...r.errors ?? { base: "failed" }
			}, this.showErrorSection(Object.keys(r.errors ?? {})), !1);
		} catch {
			return this.errors = {
				...this.errors,
				[n ?? "base"]: "failed"
			}, !1;
		} finally {
			this.busy = !1;
		}
	}
	async saveDraft() {
		let e = {}, t = [], n = (e) => {
			let t = this.fieldByKey(e);
			return !t || this.visible(t);
		};
		for (let [r, i] of Object.entries(Ui(this.draft, n))) i === Ti ? t.push(r) : e[r] = i;
		let { base: r, ...i } = this.errors;
		this.errors = i, await this.send(e, t, null) ? (this.draft = {}, this.switchedFrom = null, this.restarting = !0) : this.errors.base || (this.errors = {
			...this.errors,
			base: "draft_refused"
		});
	}
	cancelDraft() {
		this.draft = {}, this.switchedFrom = null, this.errors = {};
	}
	tr(e, t = {}) {
		return F(this.uiLang, e, t);
	}
	label(e) {
		return this.tr(`settings.fields.${e}.label`);
	}
	render() {
		let e = this.view;
		if (!e) return b`<div class="card skeleton" aria-hidden="true"></div>`;
		let t = Math.min(this.group, e.groups.length - 1), n = e.groups[t];
		return b`<div class="layout">
      <nav class="card groups" aria-label=${this.tr("settings.title")}>
        ${e.groups.map((e, n) => b`<button
              type="button"
              class=${n === t ? "on" : ""}
              aria-current=${n === t ? "true" : "false"}
              @click=${() => {
			this.group = n, this.tip = null;
		}}
            >
              <span>${this.tr(`settings.groups.${e.key}`)}</span>
              ${this.groupSub(e)}
            </button>`)}
      </nav>
      <section class="card fields" aria-labelledby="group-title">
        <div class="head">
          <h2 id="group-title">${this.tr(`settings.groups.${n.key}`)}</h2>
        </div>
        ${e.can_edit ? C : b`<p class="note">${this.tr("settings.readonly")}</p>`}
        ${this.restarting || this.reloading ? b`<p class="note" role="status">${this.tr("settings.restarting")}</p>` : C}
        ${n.fields.some((e) => e.reload) ? b`<p class="muted">${this.tr("settings.reload_note")}</p>` : C}
        ${n.key === "tariffs" && this.supplier() !== "own" ? b`<p class="muted">
                ${this.supplier() === "fixed" ? this.tr("settings.fixed_note") : this.tr(e.tariffs_own_kept ? "settings.supplier_note_kept" : "settings.supplier_note", { source: e.tariffs_source ?? "–" })}
              </p>` : C}
        ${n.key === "tariffs" && this.switchedFrom !== null && this.supplier() === "own" ? b`<p class="note" role="status">
                ${this.tr("settings.switched_own", { supplier: this.switchedFrom })}
              </p>` : C}
        ${n.key === "vacation" && e.vacation ? this.renderVacation(e.vacation, e.can_edit) : C}
        ${n.key === "house" ? b`<zephyr-house-editor
                .picture=${e.house_picture ?? null}
                .canEdit=${e.can_edit}
                .uiLang=${this.uiLang}
                .call=${this.houseCall}
                .sign=${this.sign}
                .base=${this.base}
                .changed=${this.reload}
              ></zephyr-house-editor>` : C}
        ${n.key === "house" ? this.renderHouse(e.house ?? [], e.can_edit) : C}
        ${n.key === "corrections" && e.aircos ? this.renderAircos(e.can_edit) : C}
        ${n.key === "battery" && this.sets?.sets.length ? this.renderSets(this.sets.sets, e.can_edit) : C}
        ${this.renderSections(n)}
        <ul>
          ${this.renderFields(this.sectionFields(n))}
        </ul>
        ${this.renderBar()}
      </section>
    </div>`;
	}
	activeSection(e) {
		let t = Vi(e.fields);
		if (!t.length) return null;
		let n = this.sectionOf[e.key];
		return n && t.includes(n) ? n : t[0];
	}
	sectionFields(e) {
		let t = this.activeSection(e);
		return t ? e.fields.filter((e) => e.section === t) : e.fields;
	}
	groupSub(e) {
		let t = Vi(e.fields), n = t.length ? t.map((e) => this.tr(`settings.sections.${e}`).toLowerCase()).join(" · ") : this.tr(`settings.group_sub.${e.key}`);
		return n && n !== `settings.group_sub.${e.key}` ? b`<small>${n}</small>` : C;
	}
	renderSections(e) {
		let t = Vi(e.fields);
		if (t.length < 2) return C;
		let n = this.activeSection(e);
		return b`<div
      class="subtabs"
      role="tablist"
      aria-label=${this.tr(`settings.groups.${e.key}`)}
    >
      ${t.map((t) => b`<button
          type="button"
          role="tab"
          aria-selected=${t === n ? "true" : "false"}
          class=${t === n ? "on" : ""}
          @click=${() => {
			this.sectionOf = {
				...this.sectionOf,
				[e.key]: t
			}, this.tip = null;
		}}
        >
          ${this.tr(`settings.sections.${t}`)}
        </button>`)}
    </div>`;
	}
	renderHouse(e, t) {
		if (!e.length) return b`<p class="muted">${this.tr("stroom.devices_hint")}</p>`;
		let n = new Map((this.appliances?.appliances ?? []).map((e) => [e.id, e])), r = (e) => (e ?? "").slice(0, 5), i = (e) => {
			let t = n.get(e.id);
			return {
				floor: e.floor,
				shown: e.shown,
				from: r(t?.window.from),
				until: r(t?.window.until),
				parts: _n.filter((e) => t?.parts?.includes(e)).join(","),
				after: !!t?.after_washer,
				name: t ? Er(t.name) ? this.friendlyName(t.name) ?? t.name : t.name : ""
			};
		}, a = this.houseDraft ?? Object.fromEntries(e.map((e) => [e.id, i(e)])), o = (e, t) => {
			this.houseDraft = {
				...a,
				[e]: {
					...a[e],
					...t
				}
			};
		}, s = (e, t) => a[e.id][t] !== i(e)[t], c = (e) => {
			let t = n.get(e.id);
			return !!t && a[e.id].name.trim() !== t.name;
		}, l = (t) => {
			if (!n.has(t.id) || !c(t)) return null;
			let r = a[t.id].name.trim();
			return r ? r.length > 40 ? "settings.appl_name_long" : e.some((e) => e.id !== t.id && n.has(e.id) && a[e.id].name.trim().toLowerCase() === r.toLowerCase()) ? "settings.appl_name_taken" : null : "settings.appl_name_empty";
		}, u = e.some((e) => l(e)), d = e.some((e) => Object.keys(a[e.id]).some((t) => s(e, t))), f = this.view?.house_picture, p = !f?.custom && f?.style === "alt", m = !f?.custom && f?.style === "schema", h = p ? [
			"first",
			"ground",
			"shed",
			"outside"
		] : [
			"attic",
			"first",
			"ground",
			"shed",
			"outside"
		], g = (e) => p && e === "attic" ? "first" : e, ee = async () => {
			let t = e.filter((e) => n.has(e.id) && (s(e, "parts") || s(e, "after") || c(e))).map((e) => ({
				id: e.id,
				...c(e) ? { name: a[e.id].name.trim() } : {},
				parts: a[e.id].parts.split(",").filter(Boolean),
				...n.get(e.id)?.kind.startsWith("dryer") ? { after_washer: a[e.id].after } : {}
			}));
			e.some((e) => s(e, "floor") || s(e, "shown")) && await this.saveHouse?.(Object.fromEntries(e.map((e) => [e.id, a[e.id].floor])), e.filter((e) => !a[e.id].shown).map((e) => e.id)), t.length && await this.saveAppliances?.(t), this.houseDraft = null, this.nameEditing = /* @__PURE__ */ new Set();
		};
		return b`<div class="applintro">
        <p class="muted">${this.tr("settings.appl_which")}</p>
        ${t ? b`<button
                type="button"
                class="ghost"
                @click=${() => {
			history.pushState(null, "", "/config/integrations/integration/zephyr"), window.dispatchEvent(new CustomEvent("location-changed"));
		}}
              >
                + ${this.tr("settings.appl_add")}
              </button>` : C}
      </div>
      <p class="muted">${this.tr("settings.house_note")}</p>
      <ul class="house">
        ${e.map((e) => {
			let r = n.get(e.id), i = a[e.id];
			return b`<li>
            <div class="hname">
              ${r && !this.nameEditing.has(e.id) && !Er(r.name) && !l(e) ? b`<span class="nameline"
                      ><b>${i.name}</b>${t ? b`<button
                              type="button"
                              class="pen"
                              title=${this.tr("stroom.rename")}
                              aria-label=${this.tr("stroom.rename")}
                              @click=${async () => {
				this.nameEditing = /* @__PURE__ */ new Set([...this.nameEditing, e.id]), await this.updateComplete, this.renderRoot.querySelector(`#name-${e.id}`)?.focus();
			}}
                            >
                              ✎
                            </button>` : C}</span
                    >` : r ? b`<input
                          class="nameinput"
                          id=${`name-${e.id}`}
                          type="text"
                          maxlength="40"
                          aria-label=${this.tr("settings.appl_name")}
                          .value=${i.name}
                          ?disabled=${!t}
                          @input=${(t) => o(e.id, { name: t.target.value })}
                        />${Er(r.name) ? b`<small class="warn"
                                >${this.tr("settings.appl_name_hint", { id: r.name })}</small
                              >` : C}${l(e) ? b`<small class="error" role="alert"
                                >${this.tr(l(e))}</small
                              >` : C}` : b`<b>${e.name ?? this.tr(`stroom.kind_${e.kind}`)}</b>`}
              <small
                >${r ? r.profile === "learned" ? this.tr("settings.appl_learned", { n: r.runs_seen }) : this.tr("settings.appl_default") : this.tr("settings.appl_airco")}</small
              >
              ${r && t ? this.confirmRemove === e.id ? b`<span class="confirm" role="alert"
                        >${this.tr("settings.appl_remove_ask")}
                        <button
                          type="button"
                          class="link danger"
                          @click=${async () => {
				this.confirmRemove = null, await this.removeAppliance?.(e.id);
			}}
                        >
                          ${this.tr("settings.appl_remove")}
                        </button>
                        <button
                          type="button"
                          class="link"
                          @click=${() => this.confirmRemove = null}
                        >
                          ${this.tr("settings.cancel")}
                        </button></span
                      >` : b`<button
                        type="button"
                        class="link small"
                        @click=${() => this.confirmRemove = e.id}
                      >
                        ${this.tr("settings.appl_remove")}
                      </button>` : C}
              ${r?.base_load ? b`<small class="note">${this.tr("settings.appl_base_load")}</small>` : C}
            </div>
            <div class="hfields">
              ${r ? b`<div
                      class="parts"
                      role="group"
                      aria-label=${this.tr("settings.appl_parts")}
                    >
                      ${_n.map((n) => {
				let r = i.parts.split(",").includes(n);
				return b`<button
                          type="button"
                          class="part ${r ? "on" : ""}"
                          aria-pressed=${r ? "true" : "false"}
                          title=${this.tr(`settings.part_hours.${n}`)}
                          ?disabled=${!t}
                          @click=${() => {
					let t = _n.filter((e) => e === n ? !r : i.parts.split(",").includes(e));
					t.length && o(e.id, { parts: t.join(",") });
				}}
                        >
                          ${this.tr(`settings.parts.${n}`)}
                        </button>`;
			})}
                    </div>` : C}
              ${m ? b`<span class="muted small floorkept"
                      >${this.tr("settings.house_floor")}:
                      ${i.floor ? this.tr(`settings.floors.${g(i.floor)}`) : "–"}<br />${this.tr("settings.house_floor_scheme")}</span
                    >` : b`<label
                      title=${e.kind === "airco" && this.view?.aircos ? this.tr("aircos.floor_there") : ""}
                      >${this.tr("settings.house_floor")}<select
                        .value=${g(i.floor)}
                        ?disabled=${!t || e.kind === "airco" && !!this.view?.aircos}
                        @change=${(t) => o(e.id, { floor: t.target.value })}
                      >
                        ${h.map((e) => b`<option value=${e} ?selected=${e === g(i.floor)}>${this.tr(`settings.floors.${e}`)}</option>`)}
                      </select></label
                    >`}
              <label class="check"
                ><input
                  type="checkbox"
                  .checked=${i.shown}
                  ?disabled=${!t}
                  @change=${(t) => o(e.id, { shown: t.target.checked })}
                />${this.tr("settings.appl_shown")}</label
              >
              ${r?.kind.startsWith("dryer") ? b`<label class="check wide"
                      ><input
                        type="checkbox"
                        .checked=${i.after}
                        ?disabled=${!t}
                        @change=${(t) => o(e.id, { after: t.target.checked })}
                      /><span
                        ><b>${this.tr("settings.appl_after")}</b> —
                        ${this.tr("settings.appl_after_help")}</span
                      ></label
                    >` : C}
            </div>
          </li>`;
		})}
      </ul>
      ${d && t ? b`<div class="vacrow">
              <button
                type="button"
                class="primary"
                ?disabled=${u}
                @click=${() => void ee()}
              >
                ${this.tr("settings.save")}
              </button>
              <button
                type="button"
                class="ghost"
                @click=${() => {
			this.houseDraft = null, this.nameEditing = /* @__PURE__ */ new Set();
		}}
              >
                ${this.tr("settings.discard")}
              </button>
            </div>` : C}`;
	}
	aircoList() {
		return this.aircoDraft ?? ei(this.view?.aircos ?? []);
	}
	setAirco(e, t) {
		let n = this.aircoList().map((n, r) => r === e ? {
			...n,
			...t
		} : n);
		this.aircoDraft = n;
		let r = Object.keys(t).map((t) => `${e}.${t}`);
		this.aircoErrors = Object.fromEntries(Object.entries(this.aircoErrors).filter(([e]) => !r.includes(e))), this.aircoNote = null;
	}
	aircoField(e, t) {
		return {
			key: `airco.${e}.${t}`,
			kind: "entity",
			default: null,
			unit: null,
			min: null,
			max: null,
			step: null,
			options: [],
			device_class: t === "energy_entity" ? "energy" : t === "power_entity" ? "power|current" : t === "voltage_entity" ? "voltage" : t === "outdoor_entity" ? "temperature" : null,
			optional: t !== "energy_entity",
			reload: !0,
			tariff: !1,
			domain: t === "climate_entity" ? "climate" : "sensor",
			multiple: !1,
			value: null,
			modified: !1
		};
	}
	aircoEntity(e, t, n) {
		let r = this.aircoList()[e], i = this.aircoField(e, t), a = r[t], o = `a-${e}-${t}`, s = a ? this.choices(i).find((e) => e.id === a) ?? {
			id: a,
			name: this.friendlyName(a) ?? a
		} : null, c = this.aircoErrors[`${e}.${t}`] ?? this.errors[i.key];
		return b`<label for=${o}>${this.tr(`aircos.${t}`)}</label>
      <div class="afield">
        <span class="entityrow">
          ${this.picker(i, o, s ? yi(s) : "", !n || this.aircoBusy, (n, r) => {
			this.errors = Object.fromEntries(Object.entries(this.errors).filter(([e]) => e !== i.key)), n ? this.setAirco(e, { [t]: n }) : r.trim() ? this.localError(i, "entity_missing") : this.setAirco(e, { [t]: "" });
		})}
          ${a && t !== "energy_entity" && n ? b`<button
                  type="button"
                  class="clear"
                  aria-label=${this.tr("settings.clear")}
                  @click=${() => this.setAirco(e, { [t]: "" })}
                >
                  ×
                </button>` : C}
        </span>
        ${c ? b`<span class="error" role="alert">${this.tr(`aircos.errors.${c}`)}</span>` : C}
        ${t === "power_entity" ? this.aircoMeterHint(e) : C}
        ${t === "outdoor_entity" && !a ? b`<span class="hint">${this.tr("aircos.outdoor_hint")}</span>` : C}
      </div>`;
	}
	renderSharedMeter(e, t) {
		let n = this.shared[e];
		if (!n?.mates.length) return this.renderOutdoorUnit(e);
		let r = n.mates.map((e) => this.sharedNames(e)).join(", ");
		if (n.counterDiffers) {
			let i = n.mates.find((t) => this.aircoList()[t].energy_entity !== this.aircoList()[e].energy_entity);
			return b`<span></span>
        <div class="afield">
          <p class="snote warn" role="alert">
            ${this.tr("aircos.shared_differs", { names: r })}
          </p>
          ${t ? b`<button
                  type="button"
                  class="link small"
                  @click=${() => this.setAirco(e, { energy_entity: this.aircoList()[i].energy_entity })}
                >
                  ${this.tr("aircos.shared_take", { name: this.sharedNames(i) })}
                </button>` : C}
        </div>`;
		}
		return b`<span></span>
      <div class="afield">
        <p class="snote">${this.tr("aircos.shared_ok", { names: r })}</p>
      </div>`;
	}
	renderOutdoorUnit(e) {
		let t = this.aircoList()[e], n = this.view?.aircos?.find((e) => e.id === t.id)?.power_shared_with ?? [];
		if (!n.length) return C;
		let r = this.aircoList().filter((e) => n.includes(e.id)).map((e) => e.name || e.id).join(", ");
		return b`<span></span>
      <div class="afield">
        <p class="snote">${this.tr("aircos.outdoor_ok", { names: r })}</p>
      </div>`;
	}
	renderExtraCounters(e, t) {
		let n = this.aircoList()[e];
		if (n.kind === "airco" && !n.extra_energy.length) return C;
		let r = this.aircoField(e, "energy_entity");
		return b`${n.extra_energy.map((i, a) => {
			let o = `a-${e}-extra-${a}`, s = {
				...r,
				key: `airco.${e}.extra.${a}`,
				optional: !0
			}, c = i ? this.choices(s).find((e) => e.id === i) ?? {
				id: i,
				name: this.friendlyName(i) ?? i
			} : null, l = this.aircoErrors[`${e}.energy_entities.${a + 1}`], u = (t) => this.setAirco(e, { extra_energy: n.extra_energy.map((e, n) => n === a ? t : e) });
			return b`<label for=${o}
          >${this.tr("aircos.extra_counter", { n: a + 2 })}</label
        >
        <div class="afield">
          <span class="entityrow">
            ${this.picker(s, o, c ? yi(c) : "", !t || this.aircoBusy, (e, t) => {
				e ? u(e) : t.trim() ? this.localError(s, "entity_missing") : u("");
			})}
            ${t ? b`<button
                    type="button"
                    class="clear"
                    aria-label=${this.tr("settings.clear")}
                    @click=${() => this.setAirco(e, { extra_energy: n.extra_energy.filter((e, t) => t !== a) })}
                  >
                    ×
                  </button>` : C}
          </span>
          ${l ? b`<span class="error" role="alert">${this.tr(`aircos.errors.${l}`)}</span>` : C}
        </div>`;
		})}
    ${t && n.kind !== "airco" ? b`<span></span>
            <div class="afield">
              <button
                type="button"
                class="link addcounter"
                ?disabled=${this.aircoBusy}
                @click=${() => this.setAirco(e, { extra_energy: [...n.extra_energy, ""] })}
              >
                + ${this.tr("aircos.add_counter")}
              </button>
            </div>` : C}`;
	}
	renderAircoModes(e, t, n) {
		return b`<span class="alabel" id=${`a-${e}-modes`}
        >${this.tr("aircos.modes_label")}</span
      >
      <div class="afield">
        <div class="chips" role="group" aria-labelledby=${`a-${e}-modes`}>
          ${qr.map((r) => {
			let i = t.excluded_modes.includes(r);
			return b`<button
              type="button"
              class=${i ? "chip on" : "chip"}
              aria-pressed=${i ? "true" : "false"}
              ?disabled=${!n || this.aircoBusy}
              @click=${() => this.setAirco(e, Yr(t, r))}
            >
              ${this.tr(`settings.options.${r}`)}
            </button>`;
		})}
        </div>
        <span class="hint"
          >${this.tr(t.excluded_modes.length ? "aircos.modes_on" : "aircos.modes_none")}</span
        >
      </div>`;
	}
	renderAircoTemp(e, t) {
		let n = this.aircoList()[e], r = `a-${e}-temperature`, i = this.aircoErrors[`${e}.heating_limit_c`];
		return b`<label for=${r}>${this.tr("aircos.temperature")}</label>
      <div class="afield">
        <button
          id=${r}
          type="button"
          role="switch"
          class="switch"
          aria-checked=${n.temperature ? "true" : "false"}
          ?disabled=${!t || this.aircoBusy}
          @click=${() => this.setAirco(e, { temperature: !n.temperature })}
        >
          <span></span>
        </button>
        ${n.temperature ? C : b`<span class="hint">${this.tr("aircos.temperature_hint")}</span>`}
      </div>
      ${n.temperature ? b`<div class="tbox">
              <div class="agrid">
                <label for=${`a-${e}-limit`}
                  >${this.tr("aircos.heating_limit")}</label
                >
                <div class="afield">
                  <span class="num">
                    <input
                      id=${`a-${e}-limit`}
                      type="text"
                      inputmode="decimal"
                      placeholder=${String(Qr.default)}
                      .value=${Wr(n.heating_limit_c)}
                      ?disabled=${!t || this.aircoBusy}
                      @input=${(t) => this.setAirco(e, { heating_limit_c: t.target.value })}
                    />
                    <span class="unit">°C</span>
                  </span>
                  ${i ? b`<span class="error" role="alert"
                          >${this.tr(`aircos.errors.${i}`, {
			min: Qr.min,
			max: Qr.max
		})}</span
                        >` : b`<span class="hint"
                          >${this.tr("aircos.heating_limit_hint")}</span
                        >`}
                </div>
                ${this.renderCoolingLimit(e, t)}
                ${this.aircoEntity(e, "outdoor_entity", t)}
              </div>
              ${this.renderLearned(n)}
            </div>` : C}`;
	}
	renderCoolingLimit(e, t) {
		let n = this.aircoList()[e], r = this.view?.aircos?.find((e) => e.id === n.id);
		if (n.kind !== "airco" || !(r?.can_cool ?? r?.learned?.can_cool)) return C;
		let i = this.aircoErrors[`${e}.cooling_limit_c`];
		return b`<label for=${`a-${e}-cool`}
        >${this.tr("aircos.cooling_limit")}</label
      >
      <div class="afield">
        <span class="num">
          <input
            id=${`a-${e}-cool`}
            type="text"
            inputmode="decimal"
            placeholder=${String($r.default)}
            .value=${Wr(n.cooling_limit_c)}
            ?disabled=${!t || this.aircoBusy}
            @input=${(t) => this.setAirco(e, { cooling_limit_c: t.target.value })}
          />
          <span class="unit">°C</span>
        </span>
        ${i ? b`<span class="error" role="alert"
                >${this.tr(`aircos.errors.${i}`, {
			min: $r.min,
			max: $r.max
		})}</span
              >` : b`<span class="hint"
                >${this.tr("aircos.cooling_limit_hint")}</span
              >`}
      </div>`;
	}
	learnedModeLine(e, t, n) {
		let r = this.tr(`aircos.mode_${e}`), i = this.tr(`aircos.learned_days_${e}`, { n: t.days ?? 0 }), a = t.last && Date.now() - Date.parse(t.last) > 2592e6 && t.last ? Zr(t.last) : null, o = a ? ` (${this.tr(`aircos.season.${a.season}`)} ${a.year})` : "";
		return t.active ? b`<p>
        <b>${r}:</b>
        ${this.tr(`aircos.learned_${e}`, {
			a: n(t.kwh_per_degree_day, 2),
			w: n(t.standby_w, 0)
		})}
        · ${i}${o}
      </p>` : b`<p>
      <b>${r}:</b>
      ${t.reason === "too_little_spread" ? this.tr("aircos.learning_spread_mode", { n: t.days ?? 0 }) : t.reason === "no_slope" ? this.tr("aircos.learning_no_slope") : this.tr(`aircos.learning_${e}`, {
			n: t.days ?? 0,
			of: t.needed_days ?? 10
		})}
    </p>`;
	}
	renderLearned(e) {
		let t = this.view?.aircos?.find((t) => t.id === e.id), n = t?.temperature ? t.learned : null, r = (e, t = 1) => e === null ? "–" : new Intl.NumberFormat(this.locale, {
			minimumFractionDigits: t,
			maximumFractionDigits: t
		}).format(e), i = [], a = n?.modes;
		return n ? a && (a.heat || a.cool) ? ["heat", "cool"].forEach((e) => {
			let t = a[e];
			t && i.push(this.learnedModeLine(e, t, r));
		}) : n.active ? i.push(b`<p>
          <b
            >${this.tr("aircos.learned", {
			a: r(n.kwh_per_degree_day, 2),
			w: r(n.standby_w, 0)
		})}</b
          >
          · ${this.tr("aircos.learned_days", { n: n.days ?? 0 })}
        </p>`) : i.push(b`<p>
          ${n.reason === "too_little_spread" ? this.tr("aircos.learning_spread", { n: n.days ?? 0 }) : n.reason === "no_slope" ? this.tr("aircos.learning_no_slope") : this.tr("aircos.learning", {
			n: n.days ?? 0,
			of: n.needed_days ?? 10
		})}
        </p>`) : i.push(b`<p>${this.tr("aircos.learn_after_save")}</p>`), (n?.yesterday_measured != null || n?.yesterday_expected != null) && i.push(b`<p>
          ${n.yesterday_expected == null ? this.tr("aircos.yesterday_measured", { meas: r(n.yesterday_measured ?? null) }) : this.tr("aircos.yesterday", {
			exp: r(n.yesterday_expected),
			meas: r(n.yesterday_measured ?? null)
		})}${n.today_kwh == null ? "" : ` · ${this.tr("aircos.today", { kwh: r(n.today_kwh) })}`}
        </p>`), i.push(b`<p class="muted">
        ${this.tr(n?.active || n?.modes?.heat?.active || n?.modes?.cool?.active ? "aircos.in_plan" : "aircos.not_in_plan_yet")}
      </p>`), b`<div class="tlearn">${i}</div>`;
	}
	renderWeather(e) {
		let t = this.view?.weather, n = this.weatherDraft ?? t?.chosen ?? "", r = Object.keys(this.states ?? {}).filter((e) => e.startsWith("weather.")).sort(), i = t?.used && !t.chosen ? t.used : r[0];
		return b`<div class="agrid weather">
      <label for="a-weather">${this.tr("aircos.weather")}</label>
      <div class="afield">
        <select
          id="a-weather"
          .value=${Wr(n)}
          ?disabled=${!e || this.aircoBusy}
          @change=${(e) => this.weatherDraft = e.target.value}
        >
          <option value="">
            ${this.tr("aircos.weather_auto", { name: i ? this.friendlyName(i) ?? i : "–" })}
          </option>
          ${r.map((e) => b`<option value=${e}>${this.friendlyName(e) ?? e}</option>`)}
        </select>
        ${this.aircoErrors.weather_entity ? b`<span class="error" role="alert"
                >${this.tr(`aircos.errors.${this.aircoErrors.weather_entity}`)}</span
              >` : b`<span class="hint">${this.tr("aircos.weather_hint")}</span>`}
      </div>
    </div>`;
	}
	aircoMeterHint(e) {
		let t = this.aircoList()[e], n = li(t, this.states), r = this.view?.aircos?.find((e) => e.id === t.id), i = [];
		if (n === "power") i.push(b`<span class="hint">${this.tr("aircos.kind_power")}</span>`);
		else if (n === "current") {
			let e = r?.power_factor;
			i.push(b`<span class="hint"
          >${e ? this.tr("aircos.kind_current", { pf: new Intl.NumberFormat(this.locale, {
				minimumFractionDigits: 2,
				maximumFractionDigits: 2
			}).format(e) }) : this.tr("aircos.kind_current_new")}</span
        >`);
		} else t.power_entity || i.push(b`<span class="hint">${this.tr("aircos.kind_none")}</span>`);
		return r?.meter_measures_more && r.power_entity === t.power_entity && i.push(b`<span class="warnline">${this.tr("aircos.measures_more")}</span>`), i.length ? b`${i}` : C;
	}
	renderAircos(e) {
		let t = this.aircoList(), n = t.length > 1, r = this.view?.house_picture, i = !r?.custom && r?.style === "alt", a = !r?.custom && r?.style === "schema", o = i ? [
			"first",
			"ground",
			"shed",
			"outside"
		] : [
			"attic",
			"first",
			"ground",
			"shed",
			"outside"
		], s = this.weatherDraft !== null && this.weatherDraft !== (this.view?.weather?.chosen ?? ""), c = this.aircoDraft !== null && fi(this.aircoDraft, ei(this.view?.aircos ?? [])) || s, l = async () => {
			let e = ui(t, this.states);
			if (this.aircoErrors = e, !Object.keys(e).length && this.houseCall) {
				this.aircoBusy = !0;
				try {
					let e = await this.houseCall({
						type: "zephyr/aircos/update",
						aircos: di(t, this.states),
						...s ? { weather_entity: this.weatherDraft || null } : {}
					});
					if (!e.ok) {
						this.aircoErrors = e.errors ?? {};
						return;
					}
					this.aircoDraft = null, this.weatherDraft = null, this.aircoNote = this.tr(e.reload ? "settings.restarting" : "settings.saved"), e.reload ? (window.setTimeout(() => void this.reload?.(), 3e3), window.setTimeout(() => void this.reload?.(), 8e3)) : this.reload?.();
				} catch (e) {
					this.aircoErrors = { base: e?.message ?? String(e) };
				} finally {
					this.aircoBusy = !1;
				}
			}
		};
		return b`<section
      class="aircos"
      aria-label=${this.tr(n ? "aircos.title_many" : "aircos.title")}
    >
      <p class="muted">${this.tr("aircos.sub")}</p>
      ${(() => {
			let e = ri(t), n = (n) => {
				let r = e.filter((e) => t[e].kind === t[n].kind);
				return mi(t[n].name || null, r.indexOf(n), r.length, at(t[n].kind, this.uiLang));
			};
			return this.sharedNames = n, this.shared = hi(t), C;
		})()}
      ${ri(t).map((n, r, s) => {
			let c = t[n], l = li(c, this.states), u = s.filter((e) => t[e].kind === c.kind), d = new Set(t.map((e) => e.kind)).size > 1 && (r === 0 || t[s[r - 1]].kind !== c.kind) ? b`<h3 class="kindhead">
                ${this.tr(`aircos.kinds_head.${c.kind}`)}
              </h3>` : C, f = mi(null, u.indexOf(n), u.length, at(c.kind, this.uiLang));
			return b`${d}
          <div class="ac">
            <div class="achead">
              <input
                class="aname"
                type="text"
                aria-label=${this.tr("aircos.name")}
                placeholder=${f}
                .value=${c.name}
                ?disabled=${!e || this.aircoBusy}
                @input=${(e) => this.setAirco(n, { name: e.target.value })}
              />
              ${e ? b`<button
                      type="button"
                      class="link"
                      ?disabled=${this.aircoBusy}
                      @click=${() => {
				this.aircoDraft = t.filter((e, t) => t !== n), this.aircoErrors = {};
			}}
                    >
                      ${this.tr("aircos.remove")}
                    </button>` : C}
            </div>
            <div class="agrid">
              <span class="alabel">${this.tr("aircos.kind")}</span>
              <div
                class="chips"
                role="group"
                aria-label=${this.tr("aircos.kind")}
              >
                ${Xr.map((t) => b`<button
                      type="button"
                      class=${c.kind === t ? "chip on" : "chip"}
                      aria-pressed=${c.kind === t ? "true" : "false"}
                      ?disabled=${!e || this.aircoBusy}
                      @click=${() => c.kind !== t && this.setAirco(n, c.id ? {
				kind: t,
				not_from_battery: ni(t).not_from_battery
			} : ni(t))}
                    >
                      ${this.tr(`aircos.kinds.${t}`)}
                    </button>`)}
                ${c.kind === "quooker" ? b`<span class="muted small kindsub"
                        >${this.tr("aircos.kind_sub_quooker")}</span
                      >` : C}
              </div>
              ${this.aircoEntity(n, "energy_entity", e)}
              ${this.renderExtraCounters(n, e)}
              ${this.aircoEntity(n, "power_entity", e)}
              ${l === "current" ? this.aircoEntity(n, "voltage_entity", e) : C}
              ${this.renderSharedMeter(n, e)}
              ${c.kind === "airco" ? this.aircoEntity(n, "climate_entity", e) : C}
              <span class="alabel">${this.tr("settings.house_floor")}</span>
              ${a ? b`<span class="muted small"
                      >${c.floor ? this.tr(`settings.floors.${c.floor}`) : "–"}
                      · ${this.tr("settings.house_floor_scheme")}</span
                    >` : b`<div
                      class="chips"
                      role="group"
                      aria-label=${this.tr("settings.house_floor")}
                    >
                      ${o.map((t) => {
				let r = (i && c.floor === "attic" ? "first" : c.floor) === t;
				return b`<button
                          type="button"
                          class=${r ? "chip on" : "chip"}
                          aria-pressed=${r ? "true" : "false"}
                          ?disabled=${!e || this.aircoBusy}
                          @click=${() => this.setAirco(n, { floor: r ? "" : t })}
                        >
                          ${this.tr(`settings.floors.${t}`)}
                        </button>`;
			})}
                    </div>`}
              ${Jr(c) ? this.renderAircoModes(n, c, e) : b`<label for=${`a-${n}-nfb`}
                        >${this.tr("aircos.not_from_battery")}</label
                      >
                      <div class="afield">
                        <button
                          id=${`a-${n}-nfb`}
                          type="button"
                          role="switch"
                          class="switch"
                          aria-checked=${c.not_from_battery ? "true" : "false"}
                          ?disabled=${!e || this.aircoBusy}
                          @click=${() => this.setAirco(n, { not_from_battery: !c.not_from_battery })}
                        >
                          <span></span>
                        </button>
                        <span class="hint"
                          >${this.tr(c.not_from_battery ? c.kind === "airco" ? "aircos.nfb_on_airco" : c.kind === "ev" ? "aircos.nfb_on_ev" : "aircos.nfb_on" : "aircos.nfb_off")}</span
                        >
                      </div>`}
              ${c.kind === "ev" || c.kind === "quooker" ? C : this.renderAircoTemp(n, e)}
            </div>
          </div>`;
		})}
      ${e ? b`<button
              type="button"
              class="addac"
              ?disabled=${this.aircoBusy}
              @click=${() => this.aircoDraft = [...t, ti()]}
            >
              + ${this.tr("aircos.add_consumer")}
            </button>` : C}
      ${t.some((e) => e.temperature) ? this.renderWeather(e) : C}
      ${t.some((e) => e.kind === "airco") ? b`<p class="muted small">${this.tr("aircos.estimate_note")}</p>` : C}
      ${this.aircoErrors.base ? b`<p class="error" role="alert">${this.aircoErrors.base}</p>` : C}
      ${this.aircoNote ? b`<p class="note" role="status">${this.aircoNote}</p>` : C}
      ${c ? b`<div class="bar">
              <div class="barrow">
                <span>${this.tr("aircos.pending")}</span>
                <span class="buttons">
                  <button
                    type="button"
                    class="ghost"
                    ?disabled=${this.aircoBusy}
                    @click=${() => {
			this.aircoDraft = null, this.aircoErrors = {};
		}}
                  >
                    ${this.tr("settings.cancel")}
                  </button>
                  <button
                    type="button"
                    class="primary"
                    ?disabled=${this.aircoBusy || this.reloading}
                    @click=${() => void l()}
                  >
                    ${this.tr(this.aircoBusy ? "settings.saving" : "settings.save_restart")}
                  </button>
                </span>
              </div>
            </div>` : C}
    </section>`;
	}
	renderSets(e, t) {
		let n = e.length > 1, r = n ? Qt(e).find((e) => e.phase === "?")?.sets ?? [] : [], i = e.find((e) => e.id === this.editingSet), a = (e) => this.tr(e === 1 ? "sets.packs_1" : "sets.packs_n", { n: e });
		return b`<section class="setsblk" aria-labelledby="sb-title">
      <div class="sbh">
        <b id="sb-title"
          >${this.tr(n ? "settings.sets_many" : "settings.sets_one")}</b
        >
        <span>${this.tr("settings.sets_sub")}</span>
      </div>
      <ul>
        ${e.map((e) => {
			let r = Zt(e.serial), i = e.phase ?? "?";
			return b`<li class=${e.online ? "" : "off"}>
            <span class="sn">${Yt(e, this.uiLang)}</span>
            <span class="sm"
              >${e.model}${r ? ` · ${r}` : ""}${!n && e.packs.length ? ` · ${a(e.packs.length)}` : ""}${!n && e.capacity_kwh ? ` · ${new Intl.NumberFormat(this.locale, {
				minimumFractionDigits: 1,
				maximumFractionDigits: 1
			}).format(e.capacity_kwh)} kWh` : ""}${e.online ? "" : ` · ${this.tr("sets.status.offline").toLowerCase()}`}</span
            >
            <span class="ph ${i === "?" ? "unk" : i}"
              >${i === "?" ? this.tr("sets.phase_unknown") : i}</span
            >
            ${t && this.saveSets ? b`<button
                    type="button"
                    class="pen"
                    aria-label=${this.tr("sets.edit_aria", { name: Yt(e, this.uiLang) })}
                    @click=${() => this.editingSet = e.id}
                  >
                    ✎
                  </button>` : C}
          </li>`;
		})}
      </ul>
      ${r.length ? b`<p class="warnl">
              ${this.tr("settings.sets_unknown", { sets: r.map((e) => Yt(e, this.uiLang)).join(", ") })}
            </p>` : C}
      ${i ? b`<zephyr-set-edit
              .set=${i}
              .uiLang=${this.uiLang}
              .locale=${this.locale}
              .save=${this.saveSets}
              .reload=${this.reloadSets}
              @close=${() => this.editingSet = null}
            ></zephyr-set-edit>` : C}
    </section>`;
	}
	renderVacation(e, t) {
		let n = (e) => new Intl.DateTimeFormat(this.locale, {
			weekday: "short",
			day: "numeric",
			month: "long",
			hour: "2-digit",
			minute: "2-digit"
		}).format(new Date(e)), r = e.active ? e.auto ? this.tr("settings.vac_auto", { since: e.started ? n(e.started) : "–" }) : e.until ? this.tr("settings.vac_until", { until: n(e.until) }) : this.tr("settings.vac_open") : this.tr("settings.vac_off"), i = this.vacUntil ?? (e.until ? e.until.slice(0, 16) : "");
		return b`<div class=${e.active ? "vac on" : "vac"}>
      <div class="vachead">
        <span class="vacdot" aria-hidden="true"></span>
        <div>
          <strong
            >${this.tr(e.active ? "settings.vac_active" : "settings.vac_home")}</strong
          >
          <p>${r}</p>
        </div>
      </div>
      ${t ? b`<div class="vacrow">
                <label for="vac-until"
                  >${this.tr("settings.vac_until_label")}</label
                >
                <input
                  id="vac-until"
                  type="datetime-local"
                  .value=${i}
                  @change=${(e) => this.vacUntil = e.target.value || null}
                />
                ${e.active ? b`<button
                        type="button"
                        class="ghost"
                        @click=${() => void this.setVacation?.(!1, null)}
                      >
                        ${this.tr("settings.vac_stop")}
                      </button>` : b`<button
                        type="button"
                        class="primary"
                        @click=${() => void this.setVacation?.(!0, i || null)}
                      >
                        ${this.tr("settings.vac_start")}
                      </button>`}
              </div>
              <p class="muted">${this.tr("settings.vac_help")}</p>` : C}
    </div>`;
	}
	renderBar() {
		let e = Object.keys(Ui(this.draft, (e) => {
			let t = this.fieldByKey(e);
			return !t || this.visible(t);
		})).length, t = this.errors.base;
		return !e && !t ? C : b`<div
      class="bar"
      role="region"
      aria-label=${this.tr("settings.pending", { n: e })}
    >
      ${t ? b`<p class="error" role="alert">
              ${this.tr(`settings.errors.${t}`, { fields: this.refusedFields() })}
            </p>` : C}
      ${e ? b`<div class="barrow">
              <span
                >${this.tr(e === 1 ? "settings.pending_one" : "settings.pending", { n: e })}</span
              >
              <span class="buttons">
                <button
                  type="button"
                  class="ghost"
                  ?disabled=${this.busy}
                  @click=${() => this.cancelDraft()}
                >
                  ${this.tr("settings.cancel")}
                </button>
                <button
                  type="button"
                  class="primary"
                  ?disabled=${this.busy || this.reloading}
                  @click=${() => void this.saveDraft()}
                >
                  ${this.tr(this.busy ? "settings.saving" : "settings.save_restart")}
                </button>
              </span>
            </div>` : C}
    </div>`;
	}
	refusedFields() {
		return Object.entries(this.errors).filter(([e]) => e !== "base" && e in this.draft).map(([e, t]) => {
			let n = this.fieldByKey(e);
			return n ? `${this.label(e)}: ${this.errorText(n, t)}` : e;
		}).join(" · ");
	}
	fieldByKey(e) {
		return this.view?.groups.flatMap((e) => e.fields).find((t) => t.key === e);
	}
	visible(e) {
		if (e.key === "solar_shed_entities") return !1;
		if (e.key === "price_all_in") {
			if (this.shown(e)) return !0;
			let t = this.sourceList(), n = t?.candidates.find((e) => e.entity === t.current);
			return !!n?.readable && (n.status === "vat" || n.status === "markup");
		}
		return this.view?.aircos && (e.key === "excluded_energy_entity" || e.key === "excluded_climate_entity" || e.key === "excluded_hvac_modes") || e.tariff && this.supplier() === "fixed" || e.key === "tariff_markup_export_in_saldo" && Bi(this.view) || Li(e.key, this.sets?.sets.length ?? 0, this.isModified(e) || zi(e, this.shown(e))) || (e.key === "min_power_deliver" || e.key === "min_power_charge") && e.auto_source === "model" && !this.isModified(e) ? !1 : Ei(e, (e) => {
			let t = this.fieldByKey(e);
			return t ? this.shown(t) : void 0;
		});
	}
	renderFields(e) {
		let t = (e) => Oi.includes(e.key), n = (e) => Di.includes(e.key), r = (e) => ki.includes(e.key), i = ji(this.p1Interval(), e.some((e) => r(e) && (this.isModified(e) || e.key in this.draft))) ? e.filter((e) => r(e) && this.visible(e)) : [], a = !1, o = e.filter((e) => t(e) && this.visible(e)), s = this.fieldByKey("grid_phases"), c = !s || this.shown(s) === "3", l = e.filter((e) => n(e) && this.visible(e)), u = (e) => Hi.includes(e.key), d = !1, f = [], p = !1, m = !1;
		for (let s of e) u(s) ? d || (d = !0, f.push(this.renderSectionBox("solar_charge", e.filter((e) => u(e))))) : r(s) ? !a && i.length && (a = !0, f.push(this.renderTargetBox(i))) : n(s) ? !m && c && l.length && (m = !0, f.push(this.renderPhaseBox(l))) : t(s) ? !p && o.length && (p = !0, f.push(this.renderCurtailBox(o))) : f.push(this.renderField(s));
		return f;
	}
	renderPhaseBox(e) {
		let t = (t) => e.find((e) => e.key === t), n = e.some((e) => e.key.endsWith("_export_entity")), r = (e) => {
			if (!e) return b`<span></span>`;
			let t = `f-${e.key}`;
			return b`<div class="pcell">
        <label class="sr" for=${t}
          >${this.tr(`settings.fields.${e.key}.label`)}</label
        >
        ${this.control(e, t)}
        ${this.errors[e.key] ? b`<span class="error" role="alert"
                >${this.errorText(e, this.errors[e.key])}</span
              >` : C}
      </div>`;
		};
		return b`<li class="pbox">
      <div class="cbh">
        <b>${this.tr("settings.phase_box")}</b>
        <span>${this.tr("settings.phase_box_sub")}</span>
      </div>
      <div class=${n ? "pgrid pair" : "pgrid"}>
        <span></span>
        <span class="ph"
          >${this.tr(n ? "settings.phase_import" : "settings.phase_power")}</span
        >
        ${n ? b`<span class="ph">${this.tr("settings.phase_export")}</span>` : C}
        ${[
			1,
			2,
			3
		].map((e) => b`<b class="pl">L${e}</b>${r(t(`p1_l${e}_entity`))}${n ? r(t(`p1_l${e}_export_entity`)) : C}`)}
      </div>
    </li>`;
	}
	renderSectionBox(e, t) {
		let n = this.sectionHint(e);
		return b`<li class="cbox sbox">
      <div class="cbh">
        <b>${this.tr(`settings.sections.${e}`)}</b>
      </div>
      <p class="cbd">${this.tr(`settings.section_sub.${e}`)}</p>
      <ul>
        ${t.map((e) => this.renderField(e))}
      </ul>
      ${n ? b`<p class="warnline" role="note">${n}</p>` : C}
    </li>`;
	}
	sectionHint(e) {
		if (e !== "solar_charge") return null;
		let t = this.fieldByKey("solar_start_power"), n = t ? Number(this.shown(t)) : NaN, r = this.view?.min_power ?? 100;
		return Mi(n, r) ? this.tr("settings.solar_below_min", { w: r }) : null;
	}
	renderTargetBox(e) {
		let t = (e) => {
			let t = this.fieldByKey(e);
			return t ? this.shown(t) : null;
		}, n = Ni(t("target_grid_charge"), t("target_grid_deliver")), r = this.tip === "target_grid";
		return b`<li class="cbox tbox">
      <div class="cbh">
        <b>${this.tr("settings.target_box")}</b>
        <button
          type="button"
          class=${r ? "info on" : "info"}
          aria-expanded=${r ? "true" : "false"}
          aria-label=${this.tr("settings.more", { label: this.tr("settings.target_box") })}
          @click=${() => this.tip = r ? null : "target_grid"}
        >
          i
        </button>
      </div>
      <p class="cbd">
        ${this.tr("settings.target_box_sub")}
        ${(() => {
			let e = this.p1Interval();
			return e != null && e > 2.5 ? this.tr("settings.target_slow", { s: Y(e, 1, this.locale) }) : this.tr("settings.target_fast");
		})()}
      </p>
      ${r ? b`<div class="more" role="note">
              <ul class="tmore">
                ${[
			"t1",
			"t2",
			"t3",
			"t4",
			"t5"
		].map((e) => b`<li>${this.tr(`settings.target_more.${e}`)}</li>`)}
              </ul>
            </div>` : C}
      <ul>
        ${e.map((e) => this.renderField(e))}
      </ul>
      ${n ? b`<p class="warnline" role="note">
              ${this.tr("settings.target_crossed")}
            </p>` : C}
    </li>`;
	}
	p1Interval() {
		for (let e of [
			"p1_entity",
			"p1_import_entity",
			"p1_export_entity"
		]) {
			let t = this.fieldByKey(e);
			if (t && this.visible(t) && t.status?.interval_s != null) return t.status.interval_s;
		}
		return null;
	}
	supplier() {
		let e = this.fieldByKey("tariff_supplier");
		return String((e ? this.shown(e) : null) ?? this.view?.supplier ?? "own");
	}
	targetDirection(e) {
		if (!ki.includes(e.key)) return C;
		let t = Number(this.shown(e));
		if (!Number.isFinite(t)) return C;
		let n = Ai(t);
		return b`<span class="dir ${n.key}"
      >${this.tr(`settings.target_dir.${n.key}`, { w: n.w })}</span
    >`;
	}
	invList() {
		return this.invDraft ?? un(this.view?.curtail_inverters ?? []);
	}
	setInv(e, t) {
		this.invDraft = this.invList().map((n, r) => r === e ? {
			...n,
			...t
		} : n);
		let n = Object.keys(t).map((t) => `${e}.${t === "rated" ? "rated_w" : t}`);
		this.invErrors = Object.fromEntries(Object.entries(this.invErrors).filter(([e]) => !n.includes(e))), this.invNote = null;
	}
	async saveInverters() {
		let e = this.invList(), t = hn(e);
		if (this.invErrors = t, !Object.keys(t).length && this.houseCall) {
			this.invBusy = !0;
			try {
				let t = await this.houseCall({
					type: "zephyr/curtail/inverters/update",
					inverters: gn(e)
				});
				if (!t.ok) {
					this.invErrors = t.errors ?? {};
					return;
				}
				this.invDraft = null, this.invNote = this.tr(t.reload ? "settings.restarting" : "settings.saved"), t.reload ? (window.setTimeout(() => void this.reload?.(), 3e3), window.setTimeout(() => void this.reload?.(), 8e3)) : this.reload?.();
			} catch (e) {
				this.invErrors = { base: e?.message ?? String(e) };
			} finally {
				this.invBusy = !1;
			}
		}
	}
	invField(e, t) {
		return {
			key: `inv.${e}.entity`,
			kind: "entity",
			default: null,
			unit: null,
			min: null,
			max: null,
			step: null,
			options: [],
			device_class: null,
			optional: !1,
			reload: !0,
			tariff: !1,
			domain: t === "limit" ? "number" : "switch",
			multiple: !1,
			value: null,
			modified: !1
		};
	}
	renderInverter(e, t, n, r) {
		let i = !r || this.invBusy, a = this.invField(t, e.kind), o = `inv-${t}-entity`, s = e.entity ? this.choices(a).find((t) => t.id === e.entity) ?? {
			id: e.entity,
			name: this.friendlyName(e.entity) ?? e.entity
		} : null, c = (e) => this.invErrors[`${t}.${e}`], l = (e) => c(e) ? b`<span class="error" role="alert"
            >${this.tr(`settings.inverters.errors.${c(e)}`)}</span
          >` : C;
		return b`<div class="ac inv">
      <div class="achead">
        <input
          class="aname"
          type="text"
          aria-label=${this.tr("settings.inverters.name")}
          placeholder=${this.tr("settings.inverters.name_n", { n: t + 1 })}
          .value=${e.name}
          ?disabled=${i}
          @input=${(e) => this.setInv(t, { name: e.target.value })}
        />
        <span class="role ${n}"
          >${this.tr(`settings.inverters.roles.${n}`)}</span
        >
        ${r ? b`<button
                type="button"
                class="link"
                ?disabled=${this.invBusy}
                @click=${() => {
			this.invDraft = this.invList().filter((e, n) => n !== t), this.invErrors = {}, this.invNote = null;
		}}
              >
                ${this.tr("aircos.remove")}
              </button>` : C}
      </div>
      <div class="agrid">
        <span class="alabel">${this.tr("settings.inverters.kind")}</span>
        <div
          class="chips"
          role="group"
          aria-label=${this.tr("settings.inverters.kind")}
        >
          ${ln.map((n) => b`<button
                type="button"
                class=${e.kind === n ? "chip on" : "chip"}
                aria-pressed=${e.kind === n ? "true" : "false"}
                ?disabled=${i}
                @click=${() => e.kind !== n && this.setInv(t, {
			kind: n,
			entity: n === "limit" == (e.kind === "limit") ? e.entity : ""
		})}
              >
                ${this.tr(`settings.inverters.kinds.${n}`)}
              </button>`)}
        </div>
        <label for=${o}>${this.tr("settings.inverters.entity")}</label>
        <div class="afield">
          <span class="entityrow">
            ${this.picker(a, o, s ? yi(s) : "", i, (e, n) => {
			e ? this.setInv(t, { entity: e }) : n.trim() ? this.invErrors = {
				...this.invErrors,
				[`${t}.entity`]: "not_found"
			} : this.setInv(t, { entity: "" });
		})}
          </span>
          ${l("entity")}
          <span class="hint"
            >${this.tr(`settings.inverters.kind_hint.${e.kind}`)}</span
          >
        </div>
        ${e.kind === "export_limit" ? C : b`<label for=${`inv-${t}-rated`}
                  >${this.tr("settings.inverters.rated")}</label
                >
                <div class="afield">
                  <span class="entityrow">
                    <input
                      id=${`inv-${t}-rated`}
                      class="num"
                      type="text"
                      inputmode="numeric"
                      .value=${e.rated}
                      placeholder=${e.kind === "limit" ? "5000" : this.tr("settings.inverters.rated_optional")}
                      ?disabled=${i}
                      @input=${(e) => this.setInv(t, { rated: e.target.value })}
                    />
                    <span class="unit">W</span>
                  </span>
                  ${l("rated_w")}
                </div>`}
      </div>
    </div>`;
	}
	renderCurtailBox(e) {
		let t = !!this.view?.can_edit, n = this.invList(), r = pn(n), i = this.sets?.sets ?? [], a = this.invDraft !== null && mn(this.invDraft, un(this.view?.curtail_inverters ?? [])), o = [i.length ? this.tr(i.length === 1 ? "settings.inverters.count_set" : "settings.inverters.count_sets", { n: i.length }) : "", this.tr(n.length === 1 ? "settings.inverters.count_one" : "settings.inverters.count", { n: n.length })].filter(Boolean).join(" · ");
		return b`<li class="cbox">
      <div class="cbh">
        <b>${this.tr("settings.inverters.title")}</b>
        <span>${o}</span>
      </div>
      <p class="cbd">${this.tr("settings.inverters.how")}</p>
      <div class="aircos invs">
        ${(i.length ? i.map((e) => Yt(e, this.uiLang)) : [null]).map((e) => b`<div class="ac inv fixed">
              <div class="achead">
                <b class="fixname"
                  >${this.tr("settings.inverters.set_panels", { set: e ?? this.tr("settings.inverters.set") })}</b
                >
                <span class="role set"
                  >${this.tr("settings.inverters.roles.set")}</span
                >
              </div>
              <span class="hint"
                >${this.tr("settings.inverters.set_hint")}</span
              >
            </div>`)}
        ${n.map((e, n) => this.renderInverter(e, n, r[n], t))}
        ${t ? b`<button
                type="button"
                class="addac"
                ?disabled=${this.invBusy}
                @click=${() => this.invDraft = [...n, dn()]}
              >
                + ${this.tr("settings.inverters.add")}
              </button>` : C}
        ${this.invErrors.base ? b`<p class="error" role="alert">${this.invErrors.base}</p>` : C}
        ${this.invNote ? b`<p class="note" role="status">${this.invNote}</p>` : C}
        ${a ? b`<div class="bar">
                <div class="barrow">
                  <span>${this.tr("aircos.pending")}</span>
                  <span class="buttons">
                    <button
                      type="button"
                      class="ghost"
                      ?disabled=${this.invBusy}
                      @click=${() => {
			this.invDraft = null, this.invErrors = {};
		}}
                    >
                      ${this.tr("settings.cancel")}
                    </button>
                    <button
                      type="button"
                      class="primary"
                      ?disabled=${this.invBusy || this.reloading}
                      @click=${() => void this.saveInverters()}
                    >
                      ${this.tr(this.invBusy ? "settings.saving" : "settings.save_restart")}
                    </button>
                  </span>
                </div>
              </div>` : C}
      </div>
      <ul>
        ${e.map((e) => this.renderField(e))}
      </ul>
    </li>`;
	}
	renderField(e) {
		let t = this.tip === e.key, n = `f-${e.key}`;
		return this.visible(e) ? b`<li class=${e.active === !1 ? "inactive" : ""}>
        <div class="text">
          <div class="labelrow">
            <label for=${n}>${this.label(e.key)}</label>
            <button
              type="button"
              class=${t ? "info on" : "info"}
              aria-expanded=${t ? "true" : "false"}
              aria-label=${this.tr("settings.more", { label: this.label(e.key) })}
              @click=${() => this.tip = t ? null : e.key}
            >
              i
            </button>
            ${e.key in this.draft ? b`<span class="pending">${this.tr("settings.not_saved")}</span>` : C}
            ${this.saved === e.key ? b`<span class="saved" role="status">${this.tr("settings.saved")}</span>` : C}
          </div>
          <span class="help">${this.tr(`settings.fields.${e.key}.help`)}</span>
          ${t ? b`<div class="more" role="note">
                  ${this.tr(`settings.fields.${e.key}.more`, { in_use: e.in_use === void 0 || e.in_use === null ? "–" : this.display(e, e.in_use) })}
                </div>` : C}
          ${this.meta(e)} ${this.tariffSource(e)} ${this.autoLine(e)}
          ${this.preferredOverruled(e)} ${this.gridImportTip(e)}
          ${this.p1Notice(e)}
          ${this.errors[e.key] ? b`<span class="error" role="alert">${this.errorText(e, this.errors[e.key])}</span>` : C}
        </div>
        <div class="control">
          ${e.key === "price_entity" && this.sourceList() && !this.otherSource ? C : this.control(e, n)}${this.targetDirection(e)}
        </div>
      </li>
      ${e.key === "price_entity" ? this.renderSources(e) : C}` : b``;
	}
	sourceList() {
		return typeof this.sources == "object" && this.sources?.candidates.length ? this.sources : null;
	}
	async fetchSources() {
		if (this.loadPriceSources && this.sources === null) {
			this.sources = "loading";
			try {
				let e = await this.loadPriceSources();
				this.sources = e;
				let t = this.fieldByKey("price_entity");
				t && !e.current && e.recommended && !(t.key in this.draft) && (this.draft = {
					...this.draft,
					[t.key]: e.recommended
				});
			} catch {
				this.sources = "error";
			}
		}
	}
	renderSources(e) {
		if (!this.loadPriceSources) return C;
		if (this.sources === null && this.fetchSources(), this.sources === "loading") return b`<li class="srcwide">
        <span class="muted">${this.tr("settings.src_loading")}</span>
      </li>`;
		let t = this.sourceList();
		if (!t) return C;
		let n = String(this.shown(e) ?? ""), r = t.candidates.find((e) => e.entity === t.current), i = r && r.readable && r.status !== "bare" && r.status !== "unknown", a = t.candidates.find((e) => e.entity === t.recommended), o = t.candidates.find((e) => e.entity === n), s = this.sourcesOpen || this.otherSource || !o || i || !t.current && !this.sourcePicked, c = s ? t.candidates : [o], l = e.status?.replaced, u = this.fieldByKey("price_all_in");
		return b`<li class="srcwide">
      ${l ? b`<p class="warnline" role="alert">
              ${l.to ? this.tr("settings.src_replaced", {
			from: l.from ?? "",
			to: l.to
		}) : this.tr("settings.src_replaced_none", { from: l.from ?? "" })}
              <button class="linkbtn" @click=${() => this.sourcesOpen = !0}>
                ${this.tr("settings.src_choose_other")}
              </button>
            </p>` : C}
      ${i ? b`<div class="warnline">
              ${this.tr("settings.src_not_bare", { label: this.tr(`settings.src.${Gi(r).key}`) })}
              ${a && a.entity !== t.current ? b`<button
                      class="linkbtn"
                      @click=${() => this.change(e, a.entity)}
                    >
                      ${this.tr("settings.src_use", { name: a.integration ?? a.name })}
                    </button>` : C}
              <details class="srchow">
                <summary>${this.tr("settings.src_bare_how")}</summary>
                <p>${this.tr("settings.src_bare_steps")}</p>
              </details>
              ${u && !this.shown(u) ? b`<span class="muted small"
                      >${this.tr("settings.src_or_all_in")}</span
                    >` : C}
            </div>` : C}
      <div class="srclist" role="radiogroup" aria-label=${this.label(e.key)}>
        ${c.map((r) => {
			let i = Gi(r), a = r.entity === n && !this.otherSource;
			return b`<button
              type="button"
              role="radio"
              aria-checked=${a ? "true" : "false"}
              class=${`psrc ${a ? "on" : ""} ${i.pick ? "" : "off"}`}
              ?disabled=${!i.pick || this.reloading}
              @click=${() => {
				this.otherSource = !1, this.sourcesOpen = !1, this.sourcePicked = !0, this.change(e, r.entity);
			}}
            >
              <i class="radio"></i>
              <span class="sname"
                >${r.integration ?? r.name}<small>${r.entity}</small></span
              >
              <span class="chips">
                ${r.entity === t.recommended ? b`<span class="chip rec">${this.tr("settings.src_recommended")}</span>` : C}
                <span class=${`chip ${i.tone}`}
                  >${this.tr(`settings.src.${i.key}`)}</span
                >
                ${i.key === "bare" && r.resolution_minutes ? b`<span class="chip muted"
                        >${this.tr(r.resolution_minutes === 15 ? "settings.src_quarter" : "settings.src_hour")}</span
                      >` : C}
              </span>
            </button>
            ${r.reason === "supplier_all_in" && s ? b`<p class="muted small srcwhy">
                    ${this.tr("settings.errors.supplier_all_in")}
                  </p>` : C}`;
		})}
        ${s ? b`<button
                type="button"
                role="radio"
                aria-checked=${this.otherSource ? "true" : "false"}
                class=${`psrc ${this.otherSource ? "on" : ""}`}
                @click=${() => this.otherSource = !0}
              >
                <i class="radio"></i>
                <span class="sname">${this.tr("settings.src_other")}</span>
              </button>` : b`<button
                type="button"
                class="linkbtn srcchange"
                @click=${() => this.sourcesOpen = !0}
              >
                ${this.tr("settings.src_change", { n: t.candidates.length })}
              </button>`}
      </div>
      ${t.candidates.some((e) => e.readable && e.resolution_minutes === 60 && e.entity === n) ? b`<span class="muted small"
              >${this.tr("settings.src_hour_tip")}</span
            >` : C}
    </li>`;
	}
	p1Notice(e) {
		return e.key !== "p1_source" || !this.view?.p1_reports_on_change_only || this.shown(e) !== "single" ? C : b`<span class="warnline" role="note"
      >${this.tr("settings.p1_on_change")}</span
    >`;
	}
	gridImportTip(e) {
		return e.key === "max_grid_import" ? b`<span class=${(this.view?.house ?? []).some((e) => e.kind === "ev") ? "tip on" : "tip"}
      >${this.tr("settings.grid_import_tip")}</span
    >` : C;
	}
	autoLine(e) {
		if (typeof e.auto_value != "number") return C;
		let t = e.auto_value;
		if (e.key === "main_fuse") {
			let n = this.shown(e);
			if (n != null && n !== "") return C;
			let r = this.fieldByKey("grid_phases"), i = r ? String(this.shown(r)) === "3" : !1;
			return b`<span class="src"
        >${this.tr(i ? "settings.auto_fuse_3" : "settings.auto_fuse_1", { a: Y(t, 1, this.locale) })}</span
      >`;
		}
		if (e.key === "group_fuse") {
			let n = this.shown(e);
			return n != null && n !== "" ? C : b`<span class="src"
        >${this.tr("settings.auto_group_fuse", { a: Y(t, 1, this.locale) })}</span
      >`;
		}
		if (e.unit !== "W") return C;
		let n = (e) => `${Y(e, 1, this.locale)} W`, r = this.shown(e), i = r != null && r !== "";
		if (i && Number(r) > t) return b`<span class="warnline" role="note"
        >${this.tr("settings.auto_above", { w: n(t) })}</span
      >`;
		let a = e.auto_parts ?? [], o = a.length > 1 && a.every((e) => e === a[0]), s = a.length > 1 ? o ? `${a.length} × ${n(a[0])}` : a.map(n).join(" + ") : null;
		return b`<span class="src"
      >${this.tr(i ? "settings.auto_own" : s ? "settings.auto_sets" : "settings.auto_set", {
			w: n(t),
			build: s ?? ""
		})}</span
    >`;
	}
	tariffSource(e) {
		if (!e.tariff || !e.table || this.supplier() !== this.view?.supplier) return C;
		let t = e.table, n = !qi(e, this.shownTariff(e)) && e.in_use !== null, r = this.fieldByKey("tariff_supplier")?.choices?.find((e) => e.value === this.view?.supplier)?.label ?? this.view?.supplier ?? "";
		if (t.value === null && (e.in_use === null || e.in_use === void 0)) return b`<span class="src"
          >${this.tr("settings.table_unpublished", { supplier: r })}</span
        >
        <span class="warnline" role="note"
          >${e.key === "tariff_certificates_kwh" ? this.tr("settings.table_missing_certificates", { supplier: r }) : this.tr("settings.table_missing_export")}</span
        >`;
		let i = [];
		return i.push(this.tr(n ? "settings.table_own" : "settings.table_from")), t.source && i.push(this.tr("settings.table_source", { source: t.source })), t.checked && i.push(this.tr("settings.table_checked", { date: new Intl.DateTimeFormat(this.locale, { dateStyle: "short" }).format(/* @__PURE__ */ new Date(`${t.checked.slice(0, 10)}T12:00:00`)) })), t.value !== null && (n || t.incl_vat) && i.push(this.tr(t.incl_vat ? "settings.table_published" : "settings.table_value", { value: this.display(e, t.value) })), b`<span class=${n ? "src" : "src tab"}
      >${i.join(" · ")}</span
    >`;
	}
	errorText(e, t) {
		return t === "entity_domain" ? this.tr("settings.errors.entity_domain", { domain: this.domainErrors[e.key] ?? e.domain }) : t === "out_of_range" && e.min !== null && e.max !== null ? this.tr("settings.errors.range", {
			min: Y(e.min, e.step, this.locale),
			max: Y(e.max, e.step, this.locale),
			unit: e.unit ? ` ${e.unit}` : ""
		}) : this.tr(`settings.errors.${t}`);
	}
	returnTo(e) {
		return e.key.startsWith("tariff_") && e.kind === "select" ? null : e.table?.value == null ? e.auto_value == null ? e.default != null && (!Array.isArray(e.default) || e.default.length) ? this.tr("settings.back_default", { value: this.display(e, e.default) }) : null : this.tr("settings.back_auto", { value: this.display(e, e.auto_value) }) : this.tr("settings.back_table", { value: Y(e.table.value, e.step, this.locale) });
	}
	isOwn(e) {
		if (!this.isModified(e) || this.returnTo(e) === null) return !1;
		let t = this.shown(e);
		return !(e.table?.value != null && bi(Number(t), e.table.value) || e.auto_value != null && bi(Number(t), e.auto_value));
	}
	display(e, t) {
		return t == null || t === "" || Array.isArray(t) && !t.length ? this.tr("settings.none") : e.kind === "bool" ? this.tr(t ? "settings.yes" : "settings.no") : e.kind === "number" ? `${Y(Number(t), e.step, this.locale)}${e.unit ? ` ${e.unit}` : ""}` : e.kind === "select" ? e.key === "tariff_supplier" ? e.choices?.find((e) => e.value === t)?.label ?? this.tr("settings.own") : Array.isArray(t) ? t.map((e) => this.tr(`settings.options.${e}`)).join(", ") : this.optionText(e, String(t)) : (Array.isArray(t) ? t : [String(t)]).map((e) => this.friendlyName(e) ?? e).join(", ");
	}
	optionText(e, t) {
		if (e.key === "preferred_set") {
			if (!t) return this.tr("settings.preferred_none");
			let e = this.sets?.sets.find((e) => String(e.number) === t), n = this.tr("sets.set", { n: t }), r = (e?.name ?? "").trim();
			return e ? `${r || n} · ${e.model}` : n;
		}
		return this.tr(`settings.options.${t}`);
	}
	preferredOverruled(e) {
		let t = this.fieldByKey("preferred_set");
		return Ri(e.key, t ? this.shown(t) : null, this.shown(e)) ? b`<span class="meta warnline"
      >${this.tr("settings.preferred_overruled")}</span
    >` : C;
	}
	meta(e) {
		let t = [], n = this.isOwn(e), r = e.status;
		r && (r.state === "error" ? t.push(this.tr(`settings.status.${r.reason ?? "unavailable"}`)) : r.state === "unset" ? t.push(this.tr("settings.status.unset")) : r.state === "missing" ? t.push(this.tr("settings.status.missing", { entities: (r.entities ?? []).join(", ") })) : r.state === "unavailable" ? t.push(this.tr("settings.status.unavailable")) : r.mode === void 0 ? r.no_step ? t.push(this.tr("settings.status.no_step")) : r.step_interval_s != null && r.step_kwh != null ? t.push(this.tr("settings.status.steps", {
			every: Si(r.step_interval_s, this.locale),
			kwh: Y(r.step_kwh, .01, this.locale)
		})) : r.interval_s == null ? r.price_slots == null ? t.push(this.tr("settings.status.ok")) : t.push(this.tr("settings.status.slots", { n: r.price_slots })) : t.push(this.tr("settings.status.interval", { s: Y(r.interval_s, .1, this.locale) })) : t.push(r.action ? this.tr("settings.status.climate", {
			mode: this.tr(`settings.options.${r.mode}`),
			action: this.tr(`settings.actions.${r.action}`)
		}) : this.tr(`settings.options.${r.mode}`)));
		let i = n && this.editable && !(e.key in this.draft && this.draft[e.key] === Ti);
		if (!t.length && !n) return C;
		let a = r?.state === "error" ? "meta bad" : r && r.state !== "ok" && r.state !== "unset" ? "meta warn" : "meta";
		return b`${n ? b`<span class="meta own"
            >${this.tr("settings.own_value")}${i ? b` ·
                    <button
                      type="button"
                      class="link"
                      ?disabled=${this.busy}
                      @click=${() => this.reset(e)}
                    >
                      ${this.returnTo(e)}
                    </button>` : C}</span
          >` : C}${t.length ? b`<span class=${a}>${t.join(" · ")}</span>` : C}`;
	}
	control(e, t) {
		let n = !this.editable || this.busy || e.active === !1 && e.tariff, r = Ki(e, this.shownTariff(e));
		switch (e.kind) {
			case "bool": return b`<button
          id=${t}
          type="button"
          role="switch"
          class="switch"
          aria-checked=${r ? "true" : "false"}
          ?disabled=${n}
          @click=${() => this.change(e, !r)}
        >
          <span></span>
        </button>`;
			case "number": return b`<span class="num">
          <input
            id=${t}
            type="text"
            inputmode="decimal"
            placeholder=${e.auto_value == null ? "" : this.tr("settings.auto")}
            .value=${r == null ? "" : Y(Number(r), e.step, this.locale)}
            ?disabled=${n}
            aria-invalid=${this.errors[e.key] ? "true" : "false"}
            @change=${(t) => this.numberChanged(e, t.target)}
            @keydown=${(e) => e.key === "Enter" && e.target.blur()}
          />${e.unit ? b`<span class="unit">${e.unit}</span>` : C}
        </span>`;
			case "select": return e.key === "tariff_country" || e.key === "tariff_region" ? this.single(e, t, r ?? null, n) : e.key === "tariff_grid_area" ? this.gridArea(e, t, r ?? null, n) : e.key === "tariff_supplier" ? this.supplierPick(e, t, r ?? null, n) : e.multiple ? this.multi(e, t, r ?? [], n) : b`<select
          id=${t}
          .value=${Wr(String(r ?? ""))}
          ?disabled=${n}
          @change=${(t) => this.change(e, t.target.value)}
        >
          ${(e.choices ?? e.options.map((e) => ({
				value: e,
				label: null
			}))).map((t) => b`<option value=${t.value} ?selected=${t.value === r}>
                ${t.label ?? (e.key === "tariff_supplier" ? this.tr("settings.own") : this.optionText(e, t.value))}
              </option>`)}
        </select>`;
			case "entities": return this.entities(e, t, r ?? [], n);
			default: return this.entity(e, t, r ?? null, n);
		}
	}
	numberChanged(e, t) {
		let n = gi(t.value, this.locale);
		n === null ? !t.value.trim() && e.optional ? this.change(e, null) : this.localError(e, t.value.trim() ? "not_a_number" : "required") : this.change(e, n);
	}
	single(e, t, n, r) {
		return b`<div
      id=${t}
      class="chips"
      role="radiogroup"
      aria-label=${this.label(e.key)}
    >
      ${e.options.map((t) => b`<button
            type="button"
            class="chip"
            role="radio"
            aria-checked=${t === n ? "true" : "false"}
            aria-pressed=${t === n ? "true" : "false"}
            ?disabled=${r || this.busy}
            @click=${() => t === n ? void 0 : this.changeTariffPlace(e, t)}
          >
            ${this.tr(`settings.options.${t}`)}
          </button>`)}
    </div>`;
	}
	changeTariffPlace(e, t) {
		let n = this.fieldByKey("tariff_supplier"), r = this.fieldByKey("tariff_grid_area"), i = { [e.key]: t }, a = [];
		if (e.key === "tariff_country") {
			let e = n?.choices?.find((e) => e.value === n.value)?.country;
			if (e && e !== t && (i.tariff_supplier = "own"), t !== "BE") for (let e of ["tariff_region", "tariff_grid_area"]) this.fieldByKey(e)?.value != null && a.push(e);
		} else r?.value && ((r.grid_areas?.[t] ?? []).some((e) => e.value === r.value) || a.push("tariff_grid_area"));
		let { [e.key]: o, tariff_supplier: s, ...c } = this.errors;
		this.errors = c, this.send(i, a, e.key);
	}
	gridAreaNeeded() {
		return this.view?.tariffs_missing?.includes("grid_area") ? b`<span class="warnline" role="note"
          >${this.tr("settings.grid_area_needed")}</span
        >` : C;
	}
	gridArea(e, t, n, r) {
		let i = this.fieldByKey("tariff_region"), a = i ? this.shown(i) ?? null : null, o = a ? e.grid_areas?.[a] ?? [] : [];
		return a ? b`<div class="areapick">
      <select
        id=${t}
        .value=${Wr(n ?? "")}
        ?disabled=${r}
        @change=${(t) => this.change(e, t.target.value || null)}
      >
        <option value="" ?selected=${!n}>
          ${this.tr("settings.grid_area_pick")}
        </option>
        ${o.map((e) => b`<option value=${e.value} ?selected=${e.value === n}>
              ${e.label}
            </option>`)}
      </select>
      ${n ? C : this.gridAreaNeeded()}
      ${this.view?.capacity_tariff && n ? b`<div class="muted small">
              ${this.tr(this.view.capacity_tariff.incl_vat === !1 ? "settings.capacity_tariff_excl" : "settings.capacity_tariff", {
			eur: Y(this.view.capacity_tariff.eur_per_kw_year, .01, this.locale),
			min: Y(this.view.capacity_tariff.min_kw ?? 2.5, .1, this.locale)
		})}
            </div>` : C}
    </div>` : b`<span class="muted small"
          >${this.tr("settings.grid_area_region_first")}</span
        >${this.gridAreaNeeded()}`;
	}
	supplierPick(e, t, n, r) {
		let i = this.fieldByKey("tariff_country"), a = (i ? this.shown(i) : null) ?? this.view?.tariff_country ?? null, o = (e.choices ?? []).filter((e) => !e.country || !a || e.country === a || e.value === n).map((e) => ({
			value: e.value,
			label: e.label ?? this.tr("settings.own"),
			popular: e.popular,
			meta: e.kind ? this.tr(`settings.contract_kind.${e.kind}`) : void 0
		})), s = (e.choices ?? []).filter((e) => !e.country).map((e) => e.value), c = o.filter((e) => !s.includes(e.value)).length, l = this.view?.supplier_unsupported === !0, u = this.view?.tariffs_missing?.includes("fixed_per_day") === !0 && !this.fieldByKey("tariff_fixed_month")?.value, d = (e.choices ?? []).find((e) => e.value === n)?.label ?? n ?? "";
		return b`<div class="areapick supplier">
      ${this.supplierPickInner(e, t, n, r, o, s, c)}${l ? b`<span class="warnline" role="note"
              >${this.tr("settings.supplier_unsupported")}</span
            >` : C}${this.view?.tariffs_missing?.includes("supplier_values") ? b`<span class="warnline" role="note"
              >${this.tr("settings.supplier_values_missing")}</span
            >` : C}${u ? b`<span class="warnline" role="note"
              >${this.tr("settings.table_missing_fee", { supplier: d })}</span
            >` : C}
    </div>`;
	}
	supplierPickInner(e, t, n, r, i, a, o) {
		return b`<zephyr-pick
      id=${t}
      .options=${i}
      .pinned=${a}
      .value=${n}
      .label=${this.label(e.key)}
      .placeholder=${this.tr("settings.supplier_search")}
      .titles=${{
			popular: this.tr("settings.supplier_popular"),
			all: this.tr("settings.supplier_all", { n: o }),
			none: this.tr("settings.supplier_none")
		}}
      ?disabled=${r}
      @pick=${(t) => this.change(e, t.detail)}
    ></zephyr-pick>`;
	}
	multi(e, t, n, r) {
		return b`<div
      id=${t}
      class="chips"
      role="group"
      aria-label=${this.label(e.key)}
    >
      ${e.options.map((t) => b`<button
            type="button"
            class="chip"
            aria-pressed=${n.includes(t) ? "true" : "false"}
            ?disabled=${r}
            @click=${() => {
			let r = xi(n, t, e.options);
			r.length ? this.change(e, r) : this.localError(e, "choose_one");
		}}
          >
            ${this.tr(`settings.options.${t}`)}
          </button>`)}
    </div>`;
	}
	choices(e) {
		if (e.key.startsWith("airco.")) {
			let t = Number(e.key.split(".")[1]), n = this.view?.aircos?.find((e) => e.id === this.aircoList()[t]?.id)?.suggestions;
			if (e.device_class === "power|current") return pi([..._i(this.states, "sensor", "power"), ..._i(this.states, "sensor", "current")], n?.meter);
			if (e.device_class === "voltage") return pi(_i(this.states, "sensor", "voltage"), n?.voltage);
		}
		return e.key === "price_forecast_entity" ? this.forecastChoices(e) : _i(this.states, e.domain, e.device_class);
	}
	forecastChoices(e) {
		let t = (e) => {
			let t = (this.platforms?.[e] ?? "").toLowerCase();
			return t === "dyntarnl" || e.startsWith("sensor.dyntarnl") ? "DynTarNL" : t.includes("jeroen") || e.includes("jeroen") ? "jeroen.nl" : null;
		}, n = _i(this.states, e.domain, e.device_class);
		return [...n.filter((e) => t(e.id)).map((e) => {
			let n = t(e.id);
			return e.name.toLowerCase().includes(n.split(".")[0].toLowerCase()) ? e : {
				...e,
				name: `${e.name} · ${n}`
			};
		}), ...n.filter((e) => !t(e.id))];
	}
	picker(e, t, n, r, i) {
		let a = this.choices(e), o = this.pickFor === t, s = o ? Ci(a, this.pickQuery) : [], c = (t) => {
			this.pickFor = null;
			let n = wi(t, e.domain), r = vi(t, a);
			!r && n ? (this.domainErrors = {
				...this.domainErrors,
				[e.key]: e.domain
			}, this.localError(e, "entity_domain")) : i(r, t);
		}, l = (e) => {
			this.pickFor = null, i(e.id, e.id);
		};
		return b`<span class="pickwrap">
      <input
        id=${t}
        class="pick"
        type="text"
        role="combobox"
        aria-expanded=${o && s.length ? "true" : "false"}
        aria-controls=${`${t}-list`}
        aria-autocomplete="list"
        placeholder=${this.tr("settings.choose_entity")}
        autocomplete="off"
        .value=${o ? this.pickQuery : n}
        ?disabled=${r}
        aria-invalid=${this.errors[e.key] ? "true" : "false"}
        @focus=${(e) => {
			this.pickFor = t, this.pickQuery = "", this.pickIndex = 0, e.target.select();
		}}
        @input=${(e) => {
			this.pickQuery = e.target.value, this.pickIndex = 0;
		}}
        @keydown=${(e) => {
			if (o) {
				if (e.key === "ArrowDown") this.pickIndex = Math.min(s.length - 1, this.pickIndex + 1);
				else if (e.key === "ArrowUp") this.pickIndex = Math.max(0, this.pickIndex - 1);
				else if (e.key === "Enter") s[this.pickIndex] && this.pickQuery.trim() ? l(s[this.pickIndex]) : c(this.pickQuery);
				else if (e.key === "Escape") this.pickFor = null;
				else return;
				e.preventDefault();
			}
		}}
        @blur=${() => {
			if (this.pickFor !== t) return;
			let e = this.pickQuery;
			this.pickFor = null, e.trim() && c(e);
		}}
      />
      ${o && s.length ? b`<ul class="picklist" id=${`${t}-list`} role="listbox">
              ${s.map((e, t) => b`<li
                    role="option"
                    aria-selected=${t === this.pickIndex ? "true" : "false"}
                    class=${t === this.pickIndex ? "on" : ""}
                    @mousedown=${(t) => {
			t.preventDefault(), l(e);
		}}
                  >
                    <span>${e.name}</span><small>${e.id}</small>
                  </li>`)}
            </ul>` : C}
    </span>`;
	}
	entity(e, t, n, r) {
		let i = n ? this.choices(e).find((e) => e.id === n) ?? {
			id: n,
			name: this.friendlyName(n) ?? n
		} : null, a = i && i.name !== i.id;
		return b`<span
      class="entitycol"
      title=${i ? yi(i) : ""}
      ><span class="entityrow">
        ${this.picker(e, t, i ? a ? i.name : i.id : "", r, (t, n) => {
			t ? this.change(e, t) : n.trim() ? this.localError(e, "entity_missing") : e.optional ? this.change(e, null) : this.localError(e, "required");
		})}
        ${n && e.optional ? b`<button
                type="button"
                class="clear"
                ?disabled=${r}
                aria-label=${this.tr("settings.clear")}
                @click=${() => this.change(e, null)}
              >
                ×
              </button>` : C}
      </span>
      ${a && this.pickFor !== t ? b`<small class="eid">${i.id}</small>` : C}</span
    >`;
	}
	solarSpot(e) {
		let t = this.fieldByKey("solar_shed_entities");
		return (t ? this.shown(t) : null)?.includes(e) ? "shed" : "roof";
	}
	setSolarSpot(e, t) {
		let n = this.fieldByKey("solar_shed_entities");
		if (!n) return;
		let r = (this.shown(n) ?? []).filter((t) => t !== e);
		this.change(n, t === "shed" ? [...r, e] : r);
	}
	entities(e, t, n, r) {
		return b`<div class="multi">
      ${n.length ? b`<ul class="elist">
              ${n.map((t) => b`<li>
                    <span class="ename"
                      >${this.friendlyName(t) ?? t}${this.friendlyName(t) ? b`<small>${t}</small>` : C}</span
                    >
                    ${e.key === "solar_power_entities" ? b`<span
                            class="seg"
                            role="group"
                            aria-label=${this.tr("settings.solar_where")}
                          >
                            ${["roof", "shed"].map((e) => b`<button
                                  type="button"
                                  class=${this.solarSpot(t) === e ? "on" : ""}
                                  ?disabled=${r}
                                  @click=${() => this.setSolarSpot(t, e)}
                                >
                                  ${this.tr(`settings.solar_where_${e}`)}
                                </button>`)}
                          </span>` : C}
                    <button
                      type="button"
                      class="x"
                      ?disabled=${r}
                      aria-label=${`${this.tr("settings.remove")}: ${this.friendlyName(t) ?? t}`}
                      @click=${() => this.change(e, n.filter((e) => e !== t))}
                    >
                      ×
                    </button>
                  </li>`)}
            </ul>` : C}
      ${this.picker(e, t, "", r, (t, r) => {
			t ? n.includes(t) || this.change(e, [...n, t]) : r.trim() && this.localError(e, "entity_missing");
		})}
    </div>`;
	}
	static {
		this.styles = u`
    :host {
      display: block;
      color: var(--z-text);
      font-family: var(--z-font);
    }
    .card {
      background: var(--z-card);
      border: 1px solid var(--z-border);
      border-radius: 16px;
      padding: 20px 24px;
      min-width: 0;
    }
    .skeleton {
      min-height: 300px;
    }
    .layout {
      display: flex;
      flex-wrap: wrap;
      gap: 16px;
      align-items: flex-start;
    }
    .groups {
      flex: 1 1 240px;
      max-width: 300px;
      padding: 10px;
      display: flex;
      flex-direction: column;
      gap: 2px;
    }
    .groups button {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      width: 100%;
      min-height: 44px;
      padding: 10px 14px;
      border: 0;
      border-radius: 10px;
      background: transparent;
      color: var(--z-text);
      font: inherit;
      font-size: 14px;
      text-align: left;
      cursor: pointer;
    }
    .groups button.on {
      background: var(--z-text);
      color: var(--z-on-text);
      font-weight: 600;
    }
    .groups button {
      flex-direction: column;
      align-items: flex-start;
      justify-content: center;
      gap: 1px;
      text-align: left;
    }
    .groups small {
      font-size: 12px;
      font-weight: 400;
      color: var(--z-muted);
    }
    .groups button.on small {
      color: inherit;
      opacity: 0.7;
    }
    .subtabs {
      display: flex;
      gap: 2px;
      padding: 4px;
      align-self: flex-start;
      max-width: 100%;
      overflow-x: auto;
      border: 1px solid var(--z-border);
      border-radius: 999px;
      background: var(--z-track);
    }
    .subtabs button {
      display: flex;
      align-items: center;
      gap: 6px;
      min-height: 36px;
      padding: 0 16px;
      border: 0;
      border-radius: 999px;
      background: transparent;
      color: var(--z-text);
      font: inherit;
      font-weight: 600;
      white-space: nowrap;
      cursor: pointer;
    }
    .subtabs button.on {
      background: var(--z-text);
      color: var(--z-on-text);
    }
    .subtabs button:focus-visible {
      outline: 2px solid var(--z-charge);
      outline-offset: 2px;
    }
    .subtabs .dot {
      display: inline-block;
      width: 7px;
      height: 7px;
    }
    .groups button:focus-visible,
    .info:focus-visible {
      outline: 2px solid var(--z-charge);
      outline-offset: 2px;
    }
    .fields {
      flex: 999 1 520px;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    h2 {
      margin: 0;
      font-family: var(--z-font-head);
      font-size: 20px;
    }
    .note {
      margin: 0;
      padding: 10px 14px;
      border-radius: 10px;
      background: var(--z-info-bg);
      font-size: 14px;
      line-height: 1.5;
    }
    .note a {
      margin-left: 6px;
      color: var(--z-charge);
      font-weight: 600;
    }
    .muted {
      margin: 0;
      font-size: 13px;
      color: var(--z-muted);
      line-height: 1.5;
    }
    ul {
      list-style: none;
      margin: 0;
      padding: 0;
    }
    li {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: flex-start;
      gap: 10px 24px;
      padding: 16px 0;
      border-top: 1px solid var(--z-border);
    }
    li.inactive .control {
      opacity: 0.5;
    }
    .text {
      flex: 1 1 300px;
      display: flex;
      flex-direction: column;
      gap: 4px;
      min-width: 0;
    }
    .labelrow {
      display: flex;
      align-items: center;
      gap: 8px;
    }
    label {
      font-weight: 600;
      font-size: 15px;
    }
    .info {
      width: 24px;
      height: 24px;
      padding: 0;
      border-radius: 50%;
      border: 1px solid var(--z-charge);
      background: var(--z-card);
      color: var(--z-charge);
      font: inherit;
      font-size: 13px;
      font-weight: 700;
      font-style: italic;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }
    .info.on {
      background: var(--z-charge);
      color: #fff;
    }
    .dot {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: var(--z-deliver);
    }
    .help {
      font-size: 13px;
      line-height: 1.5;
      color: var(--z-muted);
    }
    .more {
      margin-top: 6px;
      padding: 12px 14px;
      border-radius: 10px;
      background: var(--z-info-bg);
      font-size: 13px;
      line-height: 1.6;
      white-space: pre-line;
      max-width: 640px;
    }
    .meta.own {
      color: var(--z-warn-text, #d9b48a);
    }
    .meta {
      font-size: 12px;
      color: var(--z-muted);
    }
    .meta.warn {
      color: var(--z-warn-text);
    }
    .control {
      flex: 0 1 auto;
      display: flex;
      align-items: center;
      min-height: 44px;
    }
    .num {
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }
    input,
    select {
      min-height: 40px;
      box-sizing: border-box;
      padding: 0 10px;
      border: 1px solid var(--z-border);
      border-radius: 8px;
      background: var(--z-bg);
      color: var(--z-text);
      font: inherit;
      font-size: 14px;
    }
    input {
      width: 110px;
      text-align: right;
      font-variant-numeric: tabular-nums;
    }
    select {
      max-width: 280px;
    }
    .unit {
      font-size: 13px;
      color: var(--z-muted);
      min-width: 44px;
    }
    .entity {
      font-size: 14px;
      max-width: 320px;
      overflow-wrap: anywhere;
      text-align: right;
    }
    .vac {
      display: flex;
      flex-direction: column;
      gap: 10px;
      padding: 14px 16px;
      border-radius: 12px;
      border: 1px solid var(--z-border);
      background: var(--z-bg);
      margin-bottom: 8px;
    }
    .vac.on {
      border-color: var(--z-charge);
      background: var(--z-info-bg);
    }
    .vachead {
      display: flex;
      gap: 12px;
      align-items: flex-start;
    }
    .vachead p {
      margin: 2px 0 0;
      font-size: 13px;
      color: var(--z-muted);
    }
    .vacdot {
      width: 12px;
      height: 12px;
      margin-top: 4px;
      border-radius: 50%;
      background: var(--z-muted);
      flex: none;
    }
    .vac.on .vacdot {
      background: var(--z-charge);
    }
    .vacrow {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px 12px;
      font-size: 14px;
    }
    .vacrow input {
      min-width: 220px;
      min-height: 40px;
      padding: 0 10px;
      border: 1px solid var(--z-border);
      border-radius: 10px;
      background: var(--z-card);
      color: var(--z-text);
      font: inherit;
    }
    .vacrow button {
      min-height: 40px;
      padding: 0 16px;
      border-radius: 10px;
      font: inherit;
      font-size: 14px;
      font-weight: 600;
      cursor: pointer;
    }
    .pending,
    .saved {
      font-size: 11px;
      padding: 1px 8px;
      border-radius: 999px;
      background: var(--z-info-bg);
      color: var(--z-muted);
    }
    .saved {
      color: var(--z-good-text, var(--z-text));
      background: var(--z-good-bg, var(--z-info-bg));
    }
    .error {
      margin: 0;
      font-size: 13px;
      color: var(--z-bad-text, #b3261e);
    }
    [aria-invalid="true"] {
      border-color: var(--z-bad-text, #b3261e);
    }
    .link {
      padding: 0;
      border: 0;
      background: none;
      color: var(--z-charge);
      font: inherit;
      font-weight: 600;
      cursor: pointer;
      text-align: left;
    }
    ul.house {
      list-style: none;
      margin: 0 0 8px;
      padding: 0;
    }
    ul.house li {
      display: grid;
      grid-template-columns: 200px 1fr;
      gap: 10px 20px;
      padding: 14px 0;
      border-bottom: 1px solid var(--z-border);
    }
    .hname {
      display: flex;
      flex-direction: column;
      align-items: flex-start;
      text-align: left;
      justify-self: stretch;
      justify-content: flex-start;
    }
    .applintro {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 16px;
    }
    .applintro p {
      margin: 0;
    }
    .applintro button {
      flex: none;
    }
    .hname .confirm {
      font-size: 12.5px;
      color: var(--z-warn-text);
    }
    .hname .link.small {
      font-size: 12px;
      padding: 0;
    }
    .link.danger {
      color: #ff8a8a;
    }
    .nameline {
      display: inline-flex;
      align-items: center;
      gap: 4px;
    }
    .hname .pen {
      flex: none;
      min-height: 0;
      padding: 0 2px;
      border: 0;
      border-radius: 4px;
      background: none;
      box-shadow: none;
      color: var(--z-muted);
      font: inherit;
      font-size: 13px;
      cursor: pointer;
    }
    .hname .pen:hover,
    .hname .pen:focus-visible {
      color: var(--z-text);
    }
    .hname .nameinput {
      width: 100%;
      max-width: 200px;
      font-weight: 600;
    }
    .hname small.warn {
      color: var(--z-warn-text);
    }
    .hname small.error {
      color: var(--z-error, #ff8a8a);
    }
    .hname small {
      color: var(--z-muted);
      font-size: 12px;
      font-weight: 400;
    }
    .parts {
      display: flex;
      flex-wrap: wrap;
      gap: 4px;
    }
    .part {
      font: inherit;
      font-size: 12px;
      padding: 4px 10px;
      border-radius: 999px;
      border: 1px solid var(--z-line, var(--divider-color));
      background: transparent;
      color: var(--secondary-text-color);
      cursor: pointer;
    }
    .part.on {
      background: var(--z-accent-soft, rgba(3, 169, 244, 0.15));
      border-color: var(--z-accent, var(--primary-color));
      color: var(--primary-text-color);
    }
    .part:disabled {
      cursor: default;
      opacity: 0.6;
    }
    .hfields {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
      gap: 10px 14px;
      align-items: end;
    }
    .hfields label {
      font-weight: 400;
      text-align: left;
      display: flex;
      flex-direction: column;
      gap: 4px;
      font-size: 12.5px;
      color: var(--z-muted);
    }
    .hfields input[type="time"] {
      min-height: 40px;
      padding: 0 10px;
      border: 1px solid var(--z-border);
      border-radius: 10px;
      background: var(--z-card);
      color: var(--z-text);
      font: inherit;
    }
    .hfields label.check {
      flex-direction: row;
      align-items: center;
      gap: 8px;
      min-height: 40px;
      color: var(--z-text);
      font-size: 13.5px;
    }
    .hfields label.wide {
      grid-column: 1 / -1;
    }
    .hfields input[type="checkbox"] {
      width: 20px;
      height: 20px;
      min-width: 0;
      min-height: 0;
      margin: 0;
      accent-color: var(--z-charge);
    }
    @media (max-width: 700px) {
      ul.house li {
        grid-template-columns: 1fr;
      }
    }
    .hfields select {
      min-height: 40px;
      padding: 0 10px;
      border: 1px solid var(--z-border);
      border-radius: 10px;
      background: var(--z-card);
      color: var(--z-text);
      font: inherit;
    }
    .setsblk {
      margin: 0 0 14px;
      border: 1px solid var(--z-border);
      border-radius: 12px;
    }
    .sbh {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: baseline;
      gap: 4px 12px;
      padding: 12px 14px 6px;
    }
    .sbh span {
      color: var(--z-muted);
      font-size: 12.5px;
    }
    .setsblk ul li {
      flex-wrap: nowrap;
      align-items: center;
      gap: 12px;
      padding: 10px 14px;
    }
    .setsblk li.off {
      opacity: 0.6;
    }
    .sn {
      min-width: 140px;
      font-weight: 600;
    }
    .sm {
      flex: 1;
      min-width: 0;
      color: var(--z-muted);
      font-size: 13px;
    }
    .ph {
      padding: 1px 8px;
      border-radius: 999px;
      font-size: 11.5px;
      font-weight: 600;
      white-space: nowrap;
    }
    .ph.L1 {
      background: color-mix(in srgb, #f2a900 22%, transparent);
    }
    .ph.L2 {
      background: color-mix(in srgb, #3d7be6 26%, transparent);
    }
    .ph.L3 {
      background: color-mix(in srgb, #16917a 28%, transparent);
    }
    .ph.unk {
      background: var(--z-track);
      color: var(--z-muted);
    }
    .pen {
      display: inline-grid;
      place-items: center;
      width: 30px;
      height: 30px;
      padding: 0;
      border: 1px solid var(--z-border);
      border-radius: 8px;
      background: none;
      color: var(--z-muted);
      font: inherit;
      cursor: pointer;
    }
    .setsblk .warnl {
      margin: 0;
      padding: 0 14px 12px;
      color: var(--z-warn-text);
      font-size: 12.5px;
    }
    @media (max-width: 600px) {
      .setsblk ul li {
        flex-wrap: wrap;
      }
      .sm {
        flex-basis: 100%;
        order: 3;
      }
    }
    li.pbox {
      display: block;
      margin: 8px 0 4px;
      padding: 12px 14px;
      border: 1px solid var(--z-border);
      border-radius: 12px;
      background: var(--z-track);
    }
    .pgrid {
      display: grid;
      grid-template-columns: 40px minmax(0, 1fr);
      gap: 8px 10px;
      align-items: center;
      margin-top: 10px;
    }
    .pgrid.pair {
      grid-template-columns: 40px minmax(0, 1fr) minmax(0, 1fr);
    }
    .pgrid .ph {
      color: var(--z-muted);
      font-size: 11.5px;
      font-weight: 600;
      letter-spacing: 0.04em;
      text-transform: uppercase;
    }
    .pcell {
      min-width: 0;
    }
    .pcell .entityrow,
    .pcell .pickwrap {
      display: flex;
      width: 100%;
      min-width: 0;
    }
    .pcell .pickwrap {
      flex: 1;
    }
    .pcell input.pick {
      width: 100%;
      max-width: none;
    }
    .sr {
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip: rect(0 0 0 0);
    }
    li.cbox {
      display: block;
      margin: 8px 0 4px;
      padding: 12px 14px 4px;
      border: 1px solid var(--z-border);
      border-radius: 12px;
      background: var(--z-track);
    }
    li.cbox > ul > li:first-child,
    li.cbox li.or + li {
      border-top: 0;
    }
    .cbh {
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 12px;
    }
    .cbh b {
      font-size: 15px;
    }
    .cbh span,
    .cbd {
      color: var(--z-muted);
      font-size: 12.5px;
    }
    .cbd {
      margin: 4px 0 8px;
    }
    li.or {
      display: flex;
      align-items: center;
      gap: 10px;
      padding: 2px 0;
      border-top: 0;
      color: var(--z-muted);
      font-size: 12px;
      font-weight: 600;
      letter-spacing: 0.06em;
    }
    li.or::before,
    li.or::after {
      content: "";
      flex: 1;
      height: 1px;
      background: var(--z-border);
    }
    li.subhead {
      display: flex;
      flex-direction: column;
      gap: 2px;
      padding: 14px 0 0;
    }
    li.sbox > .warnline {
      margin: 0 0 10px;
    }
    li.tbox .cbh {
      justify-content: flex-start;
      align-items: center;
    }
    li.tbox > .warnline {
      margin: 0 0 10px;
    }
    li.tbox .more {
      white-space: normal;
    }
    ul.tmore {
      margin: 0;
      padding-left: 18px;
    }
    ul.tmore li {
      display: list-item;
      padding: 2px 0;
      border: 0;
    }
    .dir {
      margin-left: 10px;
      min-width: 9.5em;
      color: var(--z-muted);
      font-size: 12.5px;
      white-space: nowrap;
    }
    .tip {
      display: block;
      margin-top: 4px;
      color: var(--z-muted);
      font-size: 12.5px;
    }
    .tip.on {
      color: var(--z-accent, #4a8cff);
    }
    .src {
      color: var(--z-muted);
      font-size: 11.5px;
    }
    li.srcwide {
      display: block;
      padding-top: 0;
    }
    .srcwhy {
      margin: -2px 0 6px 34px;
    }
    .srchow summary {
      cursor: pointer;
      font-weight: 600;
      margin-top: 6px;
    }
    .srchow p {
      margin: 6px 0 0;
    }
    .meta.bad {
      color: var(--z-bad-text);
      font-weight: 600;
    }
    .srclist {
      display: flex;
      flex-direction: column;
      gap: 6px;
      margin-top: 4px;
    }
    .psrc {
      display: grid;
      grid-template-columns: 18px 1fr auto;
      align-items: center;
      gap: 10px;
      width: 100%;
      text-align: left;
      padding: 10px 12px;
      border-radius: 10px;
      border: 1px solid var(--z-border);
      background: transparent;
      color: var(--z-text);
      font: inherit;
      cursor: pointer;
    }
    .psrc.on {
      border-color: var(--z-accent, #6ea8ff);
      background: color-mix(in srgb, var(--z-accent, #6ea8ff) 10%, transparent);
    }
    .psrc.off {
      cursor: default;
      opacity: 0.55;
    }
    .psrc .radio {
      width: 14px;
      height: 14px;
      border-radius: 50%;
      border: 2px solid var(--z-muted);
      box-sizing: border-box;
    }
    .psrc.on .radio {
      border: 4px solid var(--z-accent, #6ea8ff);
    }
    .sname small {
      display: block;
      font-size: 11.5px;
      color: var(--z-muted);
    }
    .chips {
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
      justify-content: flex-end;
    }
    .chips .kindsub {
      flex-basis: 100%;
    }
    .areapick.supplier .warnline {
      max-width: 420px;
      text-align: left;
    }
    .areapick {
      display: flex;
      flex-direction: column;
      align-items: flex-end;
      gap: 4px;
      text-align: right;
    }
    .chip {
      padding: 1px 8px;
      border-radius: 999px;
      font-size: 11.5px;
      white-space: nowrap;
      background: var(--z-track);
      color: var(--z-muted);
    }
    .chip.good {
      background: color-mix(in srgb, #5fb37f 22%, transparent);
      color: #8fd3a8;
    }
    .chip.bad {
      background: color-mix(in srgb, #e06c6c 22%, transparent);
      color: #f0a0a0;
    }
    .chip.warn {
      background: color-mix(in srgb, #e8954a 22%, transparent);
      color: #f2b885;
    }
    .chip.rec {
      background: color-mix(in srgb, var(--z-accent, #6ea8ff) 25%, transparent);
      color: var(--z-text);
    }
    .srcchange {
      align-self: flex-start;
      padding: 2px 0 0;
    }
    .linkbtn {
      background: none;
      border: 0;
      padding: 0 0 0 6px;
      color: var(--z-accent, #6ea8ff);
      font: inherit;
      cursor: pointer;
      text-decoration: underline;
    }
    .warnline {
      color: var(--z-warn-text, #7a4a06);
      background: var(--z-warn-bg, #fdf0dc);
      border-radius: 8px;
      padding: 6px 10px;
      font-size: 12.5px;
    }
    .pickwrap {
      position: relative;
      display: inline-block;
      flex: 1 1 auto;
      min-width: 0;
    }
    .pickwrap .pick {
      width: 100%;
    }
    .picklist {
      position: absolute;
      z-index: 5;
      left: 0;
      right: 0;
      top: calc(100% + 4px);
      margin: 0;
      padding: 0;
      list-style: none;
      background: var(--z-card);
      border: 1px solid var(--z-border);
      border-radius: 10px;
      box-shadow: 0 8px 20px rgba(0, 0, 0, 0.12);
      max-height: 300px;
      overflow: auto;
    }
    .picklist li {
      display: flex;
      flex-direction: column;
      padding: 8px 10px;
      border-top: 1px solid var(--z-border);
      cursor: pointer;
    }
    .picklist li:first-child {
      border-top: 0;
    }
    .picklist li.on,
    .picklist li:hover {
      background: color-mix(in srgb, var(--z-charge) 10%, var(--z-card));
    }
    .picklist small {
      color: var(--z-muted);
      font-size: 11.5px;
      word-break: break-all;
    }
    .entityrow {
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }
    /* Wide enough for long sensor names (OPDRACHT-ui-netbewaking-velden-en-sensorveld §2). */
    input.pick {
      width: 280px;
      max-width: 70vw;
      text-align: left;
    }
    /* Every sensor field the same width at rest; wider while choosing (name and id fit). */
    .entityrow > .pickwrap,
    .multi .pickwrap {
      flex: 0 0 auto;
      width: 280px;
      max-width: 70vw;
      transition: width 0.15s ease;
    }
    .entityrow > .pickwrap:focus-within,
    .multi .pickwrap:focus-within {
      width: clamp(280px, 32vw, 520px);
    }
    .multi .pickwrap .pick {
      width: 100%;
    }
    /* A sensor field keeps its width; the help text next to it wraps instead. */
    .control:has(.entitycol) {
      flex-shrink: 0;
    }
    .entitycol {
      display: inline-flex;
      flex-direction: column;
      align-items: flex-start;
      gap: 3px;
      min-width: 0;
    }
    .eid {
      max-width: 280px;
      font-size: 11.5px;
      color: var(--z-muted);
      word-break: break-all;
      padding-left: 2px;
    }
    .clear,
    .x {
      width: 32px;
      height: 32px;
      padding: 0;
      border: 0;
      border-radius: 50%;
      background: transparent;
      color: var(--z-muted);
      font-size: 18px;
      cursor: pointer;
    }
    .multi {
      display: flex;
      flex-direction: column;
      align-items: flex-end;
      gap: 8px;
    }
    /* Chosen sensors under each other, as wide as the field, name with the id below (07-12). */
    .elist {
      list-style: none;
      margin: 0;
      padding: 0;
      display: flex;
      flex-direction: column;
      gap: 6px;
      width: 100%;
    }
    /* A field with chosen sensors: wider on a desktop, so a name fits on one line; the picker
       below just as wide. */
    .multi:has(.elist) {
      width: clamp(280px, 32vw, 440px);
      max-width: 70vw;
      align-items: stretch;
    }
    .multi:has(.elist) .pickwrap,
    .multi:has(.elist) .pickwrap:focus-within {
      width: 100%;
      max-width: none;
    }
    .elist li {
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 7px 8px 7px 12px;
      border: 1px solid var(--z-border);
      border-radius: 10px;
      background: color-mix(in srgb, var(--z-charge) 10%, transparent);
    }
    .seg {
      display: inline-flex;
      border: 1px solid var(--z-border);
      border-radius: 999px;
      overflow: hidden;
      flex: none;
    }
    .seg button {
      border: 0;
      background: transparent;
      color: var(--z-muted);
      font: inherit;
      font-size: 12px;
      padding: 3px 10px;
      cursor: pointer;
    }
    .seg button.on {
      background: var(--z-text);
      color: var(--z-bg);
      font-weight: 600;
    }
    .ename {
      flex: 1;
      min-width: 0;
      font-size: 13px;
      font-weight: 600;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .ename small {
      display: block;
      font-weight: 400;
      font-size: 11.5px;
      color: var(--z-muted);
      word-break: break-all;
    }
    .aircos {
      display: flex;
      flex-direction: column;
      gap: 10px;
      margin-bottom: 14px;
    }
    .aircos h3 {
      margin: 0;
      font-size: 16px;
    }
    .aircos p {
      margin: 0;
    }
    /* OPDRACHT-afknijpen-meerdere-omvormers */
    .invs {
      margin: 4px 0 8px;
    }
    .inv {
      background: var(--z-card);
    }
    .inv.fixed {
      border: 1px dashed color-mix(in srgb, var(--z-muted) 55%, transparent);
      background: transparent;
    }
    .inv.fixed .hint {
      display: block;
      font-size: 12.5px;
    }
    .inv .aname {
      flex: 0 1 240px;
    }
    .inv.fixed .achead {
      justify-content: flex-start;
      margin-bottom: 4px;
    }
    .inv .achead .link {
      margin-left: auto;
    }
    .fixname {
      font-size: 15px;
    }
    .role {
      flex: none;
      padding: 2px 9px;
      border: 1px solid var(--z-border);
      border-radius: 99px;
      color: var(--z-muted);
      font-size: 12px;
      white-space: nowrap;
    }
    .role.regulator {
      color: var(--z-charge);
      border-color: color-mix(in srgb, var(--z-charge) 45%, transparent);
    }
    .role.unit {
      color: var(--z-warn-text);
      border-color: color-mix(in srgb, var(--z-warn-text) 45%, transparent);
    }
    .role.export_limit {
      color: var(--z-export);
      border-color: color-mix(in srgb, var(--z-export) 45%, transparent);
    }
    .ac {
      border: 1px solid var(--z-border);
      border-radius: 12px;
      padding: 12px 14px;
    }
    .achead {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      margin-bottom: 10px;
    }
    .aname {
      flex: 1;
      min-width: 0;
      max-width: 320px;
      padding: 6px 8px;
      border: 1px solid transparent;
      border-radius: 8px;
      background: transparent;
      color: var(--z-text);
      font: inherit;
      font-size: 15px;
      font-weight: 600;
      text-align: left;
    }
    .aname:hover,
    .aname:focus {
      border-color: var(--z-border);
    }
    .agrid {
      display: grid;
      grid-template-columns: minmax(120px, 190px) 1fr;
      gap: 8px 12px;
      align-items: start;
      font-size: 13px;
    }
    .agrid > label,
    .agrid > .alabel {
      padding-top: 8px;
      color: var(--z-muted);
      font-size: 13px;
      font-weight: 500;
    }
    .snote {
      margin: 0;
      padding: 8px 10px;
      border-radius: 8px;
      font-size: 13px;
      background: color-mix(in srgb, var(--z-charge) 12%, transparent);
    }
    .snote + .link {
      align-self: flex-start;
      padding: 4px 0 0;
    }
    .snote.warn {
      background: var(--z-warn-bg);
      color: var(--z-warn-text);
    }
    .kindhead {
      margin: 8px 0 -4px;
      font-size: 12px;
      font-weight: 600;
      color: var(--z-muted);
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }
    .addcounter {
      font-size: 13px;
      padding: 0;
      align-self: flex-start;
      text-align: left;
    }
    .tbox {
      grid-column: 1 / -1;
      margin-top: 4px;
      padding: 12px 14px;
      border-radius: 10px;
      background: color-mix(in srgb, var(--z-charge) 12%, transparent);
      border: 1px solid color-mix(in srgb, var(--z-charge) 35%, transparent);
      display: grid;
      gap: 10px;
    }
    .tlearn p {
      margin: 0;
      font-size: 13px;
    }
    .tlearn {
      display: grid;
      gap: 4px;
    }
    .agrid.weather {
      margin-top: 4px;
    }
    .agrid .chips {
      justify-content: flex-start;
      flex-wrap: wrap;
    }
    .achead .link {
      font-size: 13px;
      font-weight: 500;
      color: var(--z-muted);
    }
    .afield {
      display: flex;
      flex-direction: column;
      gap: 3px;
      min-width: 0;
    }
    .afield .hint {
      color: var(--z-muted);
      font-size: 12px;
    }
    .addac {
      padding: 10px;
      border: 1px dashed var(--z-border);
      border-radius: 12px;
      background: none;
      color: var(--z-muted);
      font: inherit;
      cursor: pointer;
    }
    @media (max-width: 600px) {
      .agrid {
        grid-template-columns: 1fr;
      }
      .agrid > label,
      .agrid > .alabel {
        padding-top: 0;
      }
    }
    .chips {
      display: flex;
      flex-wrap: wrap;
      justify-content: flex-end;
      gap: 6px;
      margin: 0;
      padding: 0;
      list-style: none;
    }
    .chip {
      display: inline-flex;
      align-items: center;
      gap: 2px;
      min-height: 36px;
      padding: 0 12px;
      border: 1px solid var(--z-border);
      border-radius: 999px;
      background: var(--z-bg);
      color: var(--z-text);
      font: inherit;
      font-size: 13px;
      cursor: pointer;
    }
    li.chip {
      padding: 0 2px 0 12px;
      border-top: 1px solid var(--z-border);
    }
    .chip[aria-pressed="true"],
    .chip.on {
      background: var(--z-info-bg);
      border-color: var(--z-charge);
      font-weight: 600;
    }
    .bar {
      position: sticky;
      bottom: 12px;
      display: flex;
      flex-direction: column;
      gap: 8px;
      padding: 12px 14px;
      border-radius: 12px;
      background: var(--z-card);
      border: 1px solid var(--z-charge);
      box-shadow: 0 4px 16px rgba(0, 0, 0, 0.12);
    }
    .barrow {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      font-size: 14px;
    }
    .buttons {
      display: flex;
      gap: 8px;
    }
    .buttons button {
      min-height: 40px;
      padding: 0 16px;
      border-radius: 10px;
      font: inherit;
      font-size: 14px;
      font-weight: 600;
      cursor: pointer;
    }
    .ghost {
      border: 1px solid var(--z-border);
      background: transparent;
      color: var(--z-text);
    }
    .primary {
      border: 0;
      background: var(--z-text);
      color: var(--z-on-text);
    }
    .switch {
      width: 48px;
      height: 28px;
      padding: 0;
      border-radius: 999px;
      border: 0;
      background: var(--z-track);
      position: relative;
      cursor: pointer;
    }
    .switch span {
      position: absolute;
      top: 3px;
      left: 3px;
      width: 22px;
      height: 22px;
      border-radius: 50%;
      background: var(--z-card);
      box-shadow: 0 1px 2px rgba(0, 0, 0, 0.2);
      transition: left 0.15s;
    }
    .switch[aria-checked="true"] {
      background: var(--z-charge);
    }
    .switch[aria-checked="true"] span {
      left: 23px;
    }
    :disabled {
      cursor: not-allowed;
    }
    @media (max-width: 700px) {
      .card {
        padding: 16px;
      }
      .groups {
        max-width: none;
        flex-direction: row;
        flex-wrap: wrap;
      }
      .groups small {
        display: none;
      }
      .groups button {
        width: auto;
      }
      .control {
        width: 100%;
      }
      .entitycol,
      .entityrow,
      .control .pickwrap {
        width: 100%;
      }
      .entityrow {
        display: flex;
      }
      .multi:has(.elist) {
        width: 100%;
        max-width: none;
      }
      .control .pickwrap,
      .entityrow > .pickwrap,
      .multi .pickwrap,
      .entityrow > .pickwrap:focus-within,
      .multi .pickwrap:focus-within {
        flex: 1;
        width: auto;
        max-width: none;
        min-width: 0;
      }
      input.pick {
        width: 100%;
        max-width: none;
      }
    }
  `;
	}
};
R([T({ attribute: !1 })], X.prototype, "view", void 0), R([T({ attribute: !1 })], X.prototype, "uiLang", void 0), R([T()], X.prototype, "locale", void 0), R([T({ attribute: !1 })], X.prototype, "friendlyName", void 0), R([T({ attribute: !1 })], X.prototype, "states", void 0), R([T({ attribute: !1 })], X.prototype, "platforms", void 0), R([T({ attribute: !1 })], X.prototype, "save", void 0), R([E()], X.prototype, "group", void 0), R([T({ attribute: !1 })], X.prototype, "openGroup", void 0), R([T({ attribute: !1 })], X.prototype, "sets", void 0), R([T({ attribute: !1 })], X.prototype, "saveSets", void 0), R([T({ attribute: !1 })], X.prototype, "reloadSets", void 0), R([T({ attribute: !1 })], X.prototype, "loadPriceSources", void 0), R([E()], X.prototype, "sources", void 0), R([E()], X.prototype, "otherSource", void 0), R([E()], X.prototype, "sourcesOpen", void 0), R([E()], X.prototype, "sourcePicked", void 0), R([E()], X.prototype, "editingSet", void 0), R([E()], X.prototype, "tip", void 0), R([E()], X.prototype, "sectionOf", void 0), R([E()], X.prototype, "draft", void 0), R([E()], X.prototype, "switchedFrom", void 0), R([E()], X.prototype, "errors", void 0), R([E()], X.prototype, "busy", void 0), R([E()], X.prototype, "saved", void 0), R([E()], X.prototype, "restarting", void 0), R([T({ type: Boolean })], X.prototype, "reloading", void 0), R([T({ attribute: !1 })], X.prototype, "houseCall", void 0), R([T({ attribute: !1 })], X.prototype, "sign", void 0), R([T({ attribute: !1 })], X.prototype, "reload", void 0), R([T()], X.prototype, "base", void 0), R([T({ attribute: !1 })], X.prototype, "saveHouse", void 0), R([E()], X.prototype, "houseDraft", void 0), R([T({ attribute: !1 })], X.prototype, "appliances", void 0), R([T({ attribute: !1 })], X.prototype, "removeAppliance", void 0), R([E()], X.prototype, "nameEditing", void 0), R([E()], X.prototype, "confirmRemove", void 0), R([T({ attribute: !1 })], X.prototype, "saveAppliances", void 0), R([T({ attribute: !1 })], X.prototype, "setVacation", void 0), R([E()], X.prototype, "vacUntil", void 0), R([E()], X.prototype, "aircoDraft", void 0), R([E()], X.prototype, "aircoBusy", void 0), R([E()], X.prototype, "aircoErrors", void 0), R([E()], X.prototype, "aircoNote", void 0), R([E()], X.prototype, "weatherDraft", void 0), R([E()], X.prototype, "invDraft", void 0), R([E()], X.prototype, "invBusy", void 0), R([E()], X.prototype, "invErrors", void 0), R([E()], X.prototype, "invNote", void 0), R([E()], X.prototype, "domainErrors", void 0), R([E()], X.prototype, "pickFor", void 0), R([E()], X.prototype, "pickQuery", void 0), R([E()], X.prototype, "pickIndex", void 0), X = R([r("zephyr-settings")], X);
// src/diag.ts
var Ji = [
	"start",
	"stop",
	"direction",
	"standby",
	"set"
];
function Yi(e) {
	return !!e.relay_mismatch && (e.set_switches ?? 0) >= 100;
}
function Xi(e) {
	return [...Ji.map((t) => e.relay_by_cause[t] ?? null), e.set_switches ?? null];
}
var Zi = [
	"charged",
	"discharged",
	"solar"
];
function Qi(e) {
	let t = 0, n = 0;
	for (let r of Zi) t += e.estimated[r] ?? 0, n += e.kwh[r] ?? 0;
	return {
		kwh: t,
		share: n > 0 ? t / n : null
	};
}
function $i(e) {
	return e.sets.flatMap((e, t) => e.gaps.map((n) => ({
		...n,
		set: e.set ?? t + 1
	}))).sort((e, t) => t.end.localeCompare(e.end));
}
function ea(e, t) {
	let n = e.find((e) => e.day === t) ?? null, r = e.filter((e) => e.day !== t), i = r.length ? r : e;
	return {
		today: n,
		mean: i.length ? i.reduce((e, t) => e + t.kwh, 0) / i.length : null
	};
}
function ta(e, t, n = {}) {
	return e == null || e === "" ? F(t, "sets.set", { n: "?" }) : n[Number(e)] ?? F(t, "sets.set", { n: e });
}
function na(e, t, n, r = {}) {
	let i = (e) => k(e, n);
	switch (e.kind) {
		case "reason": return e.text?.[t] ?? F(t, "diag.event.reason_code", { code: e.code ?? "?" });
		case "mode": return F(t, "diag.event.mode", { mode: F(t, `mode.${e.mode ?? ""}`) });
		case "test": return F(t, "diag.event.test", { power: new Intl.NumberFormat(n).format(e.power ?? 0) });
		case "excluded_on": return F(t, "diag.event.excluded_on", {
			name: ia(e, t),
			kw: i(e.power ?? 0)
		});
		case "excluded_off": return F(t, "diag.event.excluded_off", { name: ia(e, t) });
		case "flash": return F(t, "diag.event.flash", {
			set: ta(e.set, t, r),
			cause: F(t, `diag.cause.${e.cause ?? ""}`)
		});
		case "max_limit": return ra(e, t, n, r);
		case "packs": {
			let i = (e) => new Intl.NumberFormat(n, { maximumFractionDigits: 2 }).format(e ?? 0);
			return F(t, "diag.event.packs", {
				set: ta(e.set, t, r),
				from: String(e.packs?.[0] ?? "–"),
				to: String(e.packs?.[1] ?? "–"),
				kwh_from: i(e.kwh?.[0]),
				kwh_to: i(e.kwh?.[1])
			});
		}
		case "smartmode_reverted": return F(t, "diag.event.smartmode_reverted", {
			set: ta(e.set, t, r),
			count: String(e.count ?? 0)
		});
		default: return F(t, `diag.event.${e.kind}`);
	}
}
function ra(e, t, n, r = {}) {
	let i = (e) => e === null ? "–" : new Intl.NumberFormat(n).format(e), a = ["charge", "deliver"].filter((t) => e[t]).map((n) => {
		let [r, a] = e[n];
		return F(t, `diag.event.max_${n}`, {
			from: i(r),
			to: i(a)
		});
	});
	return F(t, e.charge?.[1] === 0 || e.deliver?.[1] === 0 ? "diag.event.max_limit_blocked" : "diag.event.max_limit", {
		set: ta(e.set, t, r),
		parts: a.join(", ")
	});
}
function ia(e, t) {
	let n = e.by ?? [];
	return n.length > 1 ? F(t, "diag.event.excluded_many", { n: n.length }) : at(n[0]?.[1] ?? "airco", t);
}
function aa(e) {
	return e.kind === "mode" ? "mode" : e.kind === "live" || e.kind === "shadow" || e.kind === "test" || e.kind === "test_end" ? "live" : e.kind === "excluded_on" || e.kind === "excluded_off" ? "airco" : e.kind === "flash" ? "write" : e.kind === "second_controller" || e.kind === "max_limit" || e.kind === "packs" || e.kind === "smartmode_reverted" ? "warning" : "control";
}
var oa = [
	[/^no P1 sensor chosen$/, "no_p1"],
	[/^P1 is not reporting$/, "p1_silent"],
	[/^no sets$/, "no_sets"],
	[/^set (\d+) is offline$/, "offline"],
	[/^set (\d+) reports a different serial number$/, "serial"],
	[/^set (\d+) reports an error$/, "fault"],
	[/^a write test is running$/, "test"],
	[/^set (\d+) is controlled by another system$/, "foreign"],
	[/^set (\d+) is also in (\S+)$/, "elsewhere"]
];
function sa(e, t, n = {}) {
	for (let [r, i] of oa) {
		let a = r.exec(e);
		if (a) return F(t, `control.blocker.${i}`, {
			set: a[1] ? ta(a[1], t, n) : "",
			ago: a[2] ?? "",
			integration: a[2] ?? ""
		});
	}
	return e;
}
function ca(e) {
	let t = e.house.reduce((e, t) => e + t, 0), n = e.airco.reduce((e, t) => e + t, 0), r = Math.max(0, ...e.house.map((t, n) => t + (e.airco[n] ?? 0)));
	return {
		total: t,
		aircoTotal: n,
		top: Math.max(.5, Math.ceil(r * 2) / 2),
		learned: e.counts.filter((t) => t >= e.min_count).length
	};
}
var la = [
	"charge",
	"hold",
	"hold_export",
	"deliver",
	"export"
], ua = {
	L: "charge",
	H: "hold",
	H0: "hold_export",
	N: "deliver",
	X: "export"
};
function da(e, t) {
	let n = Object.keys(ua).find((e) => ua[e] === t);
	return e.actions?.[t] ?? (n ? e.actions?.[n] : void 0);
}
function fa(e) {
	let [t, n] = e.split("→");
	return [ua[t] ?? t, ua[n ?? ""] ?? n ?? ""];
}
function pa(e) {
	return Math.abs(e.expected) < .05 ? null : (e.actual - e.expected) / Math.abs(e.expected);
}
// src/forecast-quality.ts
var ma = [
	{
		key: "rank_corr",
		better: "high"
	},
	{
		key: "cheap_hit",
		better: "high"
	},
	{
		key: "dear_hit",
		better: "high"
	},
	{
		key: "level_bias",
		better: "abs_low"
	},
	{
		key: "mean_error",
		better: "low"
	},
	{
		key: "mean_error_anchored",
		better: "low"
	}
];
function ha(e) {
	let t = /* @__PURE__ */ new Set();
	for (let n of Object.values(e.sources)) for (let e of Object.keys(n.quality)) t.add(e);
	return [...t].filter((e) => Number(e) >= 1).sort((e, t) => Number(e) - Number(t));
}
function ga(e, t) {
	let n = Object.entries(e).filter((e) => e[1] != null);
	if (n.length < 2) return null;
	let r = ([, e]) => t === "high" ? -e : t === "abs_low" ? Math.abs(e) : e;
	return n.sort((e, t) => r(e) - r(t)), r(n[0]) === r(n[1]) ? null : n[0][0];
}
function _a(e) {
	return Object.keys(e.sources).filter((t) => e.sources[t].runs > 0).sort((e, t) => e === "jeroen" ? -1 : t === "jeroen" ? 1 : e.localeCompare(t));
}
// src/self-use.ts
var va = 30;
function ya(e) {
	return e.phase_left_s + (e.phase === "standby" ? e.minutes * 60 + va : 0);
}
function ba(e) {
	let t = e.minutes * 60, n = Math.min(1, Math.max(0, 1 - e.phase_left_s / t));
	return (+(e.phase === "awake") + n) / 2;
}
function xa(e) {
	return Math.max(+(e > 0), Math.ceil(e / 60));
}
function Sa(e) {
	let t = (e, t) => e !== null && t !== null && Math.abs(e - t) > 5;
	return t(e.standby_w, e.standby_packs_w) || t(e.awake_w, e.awake_packs_w);
}
function Ca(e) {
	return e * 24 / 1e3;
}
function wa(e) {
	return e ? !e.complete && e.stopped ? {
		result: null,
		attempt: e
	} : {
		result: e,
		attempt: e.last_attempt && e.last_attempt.stopped ? e.last_attempt : null
	} : {
		result: null,
		attempt: null
	};
}
function Ta(e) {
	return `selfuse.stop.${e && [
		"live",
		"mode",
		"solar",
		"offline",
		"user",
		"restart"
	].includes(e) ? e : "other"}`;
}
function Ea(e, t, n = {}, r = "Set") {
	let i = {};
	return e.forEach((e, a) => {
		let o = t[e] ?? a + 1;
		i[e] = n[o] ?? `${r} ${o}`;
	}), i;
}
function Da(e, t) {
	return !!e?.source || !!e?.shadow && t !== !0;
}
// src/small-power.ts
function Oa(e) {
	let t = Math.max(0, Math.round(e));
	return `${Math.floor(t / 60)}:${String(t % 60).padStart(2, "0")}`;
}
function ka(e, t) {
	let n = Math.max(0, e.remaining_s - t), r = e.step_remaining_s === void 0 ? null : Math.max(0, e.step_remaining_s - t), i = r !== null && e.step_s && !e.pause ? Math.min(1, 1 - r / e.step_s) : 0;
	return {
		stepLeft: r,
		totalLeft: n,
		progress: Math.min(1, (e.step - 1 + i) / e.of)
	};
}
function Aa(e) {
	if (e.ac_w === null) return null;
	let t = Math.abs(e.asked_w), n = Math.abs(Math.abs(e.ac_w) - t);
	return (n <= 10 || n <= t * .1) && (e.stdev_w === null || e.stdev_w < 10);
}
var ja = [
	"1-30",
	"30-60",
	"60-100",
	"100-150"
], Ma = {
	fault: "set_error",
	low_load: "low_use"
}, Na = {
	fault: "set_error",
	load_jump: "jump",
	user: "stop"
};
function Pa(e) {
	if (!e || typeof e != "object") return;
	let t = (e) => Array.isArray(e) ? e.filter((e) => !!e && typeof e == "object").map((e) => {
		let t = String(e.code ?? ""), n = [
			e.value,
			e.soc,
			e.house_w,
			e.solar_w
		].find((e) => typeof e == "number");
		return {
			code: Ma[t] ?? t,
			value: n ?? null
		};
	}) : [], n = e.running, r = n && typeof n == "object" ? {
		started: "",
		step: Number(n.step) || 1,
		of: Number(n.of) || 7,
		asked_w: Number(n.asked_w) || 0,
		got_w: typeof n.reached_w == "number" ? (Number(n.asked_w) < 0 ? -1 : 1) * Math.abs(n.reached_w) : null,
		remaining_s: Number(n.left_s) || 0,
		step_remaining_s: typeof n.step_left_s == "number" ? n.step_left_s : void 0,
		step_s: typeof n.step_s == "number" ? n.step_s : void 0,
		pause: Number(n.asked_w) === 0
	} : null, i = (Array.isArray(e.runs) ? [...e.runs] : []).reverse().map((e) => ({
		start: e.started ?? "",
		end: e.finished ?? null,
		status: e.status === "done" ? "done" : "aborted",
		reason: e.reason ? Na[e.reason] ?? e.reason : null,
		soc_start: e.soc_start ?? null,
		steps: (Array.isArray(e.steps) ? e.steps : []).map((e) => ({
			asked_w: Number(e.power) || 0,
			ac_w: typeof e.ac_w == "number" ? e.ac_w : null,
			deviation_w: e.deviation_w ?? null,
			stdev_w: e.stdev_w ?? null,
			within_10w_s: e.within_10w_s ?? null,
			dc_w: e.dc_w ?? null,
			efficiency: e.efficiency ?? null
		})),
		proposal: e.proposal ? {
			deliver: e.proposal.deliver ?? null,
			charge: e.proposal.charge ?? null
		} : null
	})), a = null;
	if (Array.isArray(e.passive)) {
		let t = {};
		for (let n of e.passive) for (let [e, r] of Object.entries(n?.bands ?? {})) {
			let n = Number(r?.count) || 0;
			if (!n) continue;
			let i = t[e] ??= {
				n: 0,
				within: 0,
				ratio: [],
				last: null
			};
			i.n += n, i.within += (Number(r.within_share) || 0) * n, typeof r.median_ratio == "number" && i.ratio.push(r.median_ratio), r.last && (!i.last || r.last > i.last) && (i.last = r.last);
		}
		let n = {
			deliver: [],
			charge: []
		};
		for (let [e, r] of Object.entries(t)) {
			let [t, i] = e.split(" ");
			t !== "deliver" && t !== "charge" || !ja.includes(i) || n[t].push({
				band: i,
				samples: r.n,
				within: r.within / r.n,
				median_ratio: r.ratio.length ? r.ratio[0] : null,
				last: r.last
			});
		}
		(n.deliver.length || n.charge.length) && (a = n);
	}
	let o = t(e.refused);
	return {
		shadow: !!e.shadow,
		running: r,
		runs: i,
		passive: a,
		refused: o.length ? o : null,
		blocked: t(e.blocked)
	};
}
// src/diagnostics.ts
var Fa = 5, Ia = 3, Z = class extends w {
	constructor(...e) {
		super(...e), this.uiLang = "en", this.locale = "en", this.timeZone = "UTC", this.fqDay = "1", this.peakInfo = !1, this.runsOpen = /* @__PURE__ */ new Set(), this.kindTip = null, this.allGapsOpen = !1, this.allExecOpen = !1, this.admin = !1, this.setNumbers = {}, this.setNames = {}, this.spBusy = !1, this.spReadAt = 0, this.spNow = 0, this.selfBusy = !1, this.selfError = null, this.busy = null, this.note = null, this.dayKind = "workday", this.metric = "load";
	}
	tr(e, t = {}) {
		return F(this.uiLang, e, t);
	}
	async run(e) {
		if (!this.busy) {
			this.busy = e, this.note = null;
			try {
				if (e === "download") await this.download?.();
				else {
					let e = await this.exportCosts?.();
					e && (this.note = {
						text: this.tr("diag.exported", {
							path: e.path,
							rows: e.rows
						}),
						error: !1
					});
				}
			} catch (e) {
				this.note = {
					text: this.tr("diag.failed", { error: e?.message ?? String(e) }),
					error: !0
				};
			} finally {
				this.busy = null;
			}
		}
	}
	render() {
		let e = this.view, t = this.planCheck || e?.profile || this.appliances;
		return b`<div class="layout">
      <section class="card tools">
        <div class="intro">
          <h2>${this.tr("diag.title")}</h2>
          <p class="muted">${this.tr("diag.intro")}</p>
        </div>
        <div class="buttons">
          <button
            type="button"
            class="primary"
            ?disabled=${!e || this.busy !== null}
            @click=${() => void this.run("download")}
          >
            ${this.tr(this.busy === "download" ? "diag.busy" : "diag.download")}
          </button>
          ${this.admin ? b`<button
                  type="button"
                  class="ghost"
                  ?disabled=${this.busy !== null}
                  @click=${() => void this.run("export")}
                >
                  ${this.tr(this.busy === "export" ? "diag.busy" : "diag.export")}
                </button>` : C}
        </div>
        ${this.note ? b`<p class=${this.note.error ? "note error" : "note"} role="status">${this.note.text}</p>` : C}
      </section>
      ${t ? b`<h2 class="sec">${this.tr("diag.sec_planner")}</h2>
              ${this.planCheck || e?.profile ? b`<div class="g2">
                      ${this.planCheck ? this.renderCheck(this.planCheck) : C}
                      <div class="col">
                        ${e?.profile ? this.renderProfile(e.profile) : C}
                        ${this.planCheck ? this.safe(() => this.renderConsumersCard(this.planCheck)) : C}
                      </div>
                    </div>` : C}
              ${this.appliances ? this.renderAppliances(this.appliances) : C}` : C}
      <h2 class="sec">${this.tr("diag.sec_measure")}</h2>
      <div class="g2">
        <div class="col">
          ${e?.energy ? this.renderEnergy(e.energy) : C}
          <section class="card" aria-labelledby="wr-title">
            ${e ? this.renderCounters(e) : b`<div class="skeleton"></div>`}
          </section>
          ${e?.peaks ? this.renderPeaks(e.peaks) : C}
        </div>
        <div class="col">
          ${this.selfUse?.shadow || this.selfUse?.source ? this.safe(() => this.renderSelfUse(this.selfUse)) : C}
          ${this.smallPower ? this.safe(() => this.renderSmallPower(this.smallPower)) : C}
          ${this.forecast && _a(this.forecast).length ? this.safe(() => this.renderForecast(this.forecast)) : C}
        </div>
      </div>
      <h2 class="sec">${this.tr("diag.sec_log")}</h2>
      <section class="card events" aria-labelledby="events-title">
        <div class="head">
          <h2 id="events-title">${this.tr("diag.events")}</h2>
          <button
            type="button"
            class="ghost small"
            @click=${() => this.refresh?.()}
          >
            ${this.tr("diag.refresh")}
          </button>
        </div>
        ${e ? this.renderEvents(e) : b`<div class="skeleton"></div>`}
      </section>
    </div>`;
	}
	willUpdate(e) {
		super.willUpdate(e), e.has("smallPower") && (this.spReadAt = Date.now(), this.spNow = this.spReadAt, window.clearInterval(this.spTick), this.smallPower?.running && (this.spTick = window.setInterval(() => this.spNow = Date.now(), 1e3)));
	}
	disconnectedCallback() {
		super.disconnectedCallback(), window.clearInterval(this.spTick);
	}
	forecastNow() {
		let e = this.planForecast;
		return e?.made ? b`<p class="muted small">
      ${this.tr("plan.fc_old", {
			when: `${N(e.made, this.locale, this.timeZone)} ${M(e.made, this.locale, this.timeZone)}`,
			h: Math.round(e.run_age_h ?? 0)
		})}
      ${e.anchor && Math.abs(e.anchor.d) >= .005 ? this.tr("plan.fc_anchor", { d: `${e.anchor.d > 0 ? "+" : "−"}${O(Math.abs(e.anchor.d), this.locale)}` }) : C}
    </p>` : C;
	}
	renderForecast(e) {
		let t = _a(e), n = ha(e), r = n.includes(this.fqDay) ? this.fqDay : n[0] ?? "1", i = (t) => e.sources[t].quality[r], a = (e, t) => e === "rank_corr" ? D(t, this.locale, 2) : e === "cheap_hit" || e === "dear_hit" ? j(t * 100, this.locale) : e === "level_bias" ? `${t > 0 ? "+" : ""}${O(t, this.locale)}` : `€ ${D(t, this.locale, 3)}`, o = (e) => {
			let t = i(e)?.inside_band_raw, n = i(e)?.inside_band_scaled;
			return t == null ? "–" : n == null ? j(t * 100, this.locale) : `${j(t * 100, this.locale)} → ${j(n * 100, this.locale)}`;
		}, s = e.compare?.choice, c = t.filter((t) => e.sources[t].suspect_offset);
		return b`<section class="card fq" aria-labelledby="fq-title">
      <div class="head">
        <h2 id="fq-title">${this.tr("fq.title")}</h2>
        ${n.length > 1 ? b`<div
                class="tabs"
                role="group"
                aria-label=${this.tr("fq.ahead")}
              >
                ${n.map((e) => b`<button
                      type="button"
                      class=${e === r ? "on" : ""}
                      aria-pressed=${e === r ? "true" : "false"}
                      @click=${() => this.fqDay = e}
                    >
                      ${this.tr("fq.day", { n: e })}
                    </button>`)}
              </div>` : C}
      </div>
      <p class="muted">${this.tr("fq.sub", { n: r })}</p>
      <table class="fqt">
        <thead>
          <tr>
            <th></th>
            ${t.map((t) => b`<th>${e.sources[t].name}</th>`)}
          </tr>
        </thead>
        <tbody>
          ${ma.map((e) => {
			let n = Object.fromEntries(t.map((t) => [t, i(t)?.[e.key]]));
			if (t.every((e) => n[e] == null)) return C;
			let r = ga(n, e.better);
			return b`<tr>
              <td>${this.tr(`fq.${e.key}`)}</td>
              ${t.map((t) => b`<td class=${r === t ? "best" : ""}>
                    ${n[t] == null ? "–" : a(e.key, n[t])}
                  </td>`)}
            </tr>`;
		})}
          <tr>
            <td>${this.tr("fq.band")}</td>
            ${t.map((e) => b`<td>${o(e)}</td>`)}
          </tr>
        </tbody>
      </table>
      ${t.length > 1 ? b`<p class="fqpick">
              <b>${this.tr("fq.choice")}</b>
              ${s?.advice ? this.tr("fq.advice", {
			name: e.sources[s.better]?.name ?? s.better,
			why: s.reasons.map((e) => this.tr(`fq.why.${e.split(":")[0]}`)).join(", ")
		}) : this.tr("fq.no_advice", {
			n: e.compare?.days ?? 0,
			of: 14
		})}
            </p>` : C}
      ${this.forecastNow()}
      ${i(t[0])?.mean_error_anchored != null && !e.anchor_on ? b`<p class="muted small">${this.tr("fq.anchor_hint")}</p>` : C}
      ${c.map((t) => {
			let n = e.sources[t].suspect_offset;
			return b`<p class="warnline" role="note">
          ${this.tr("fq.offset", {
				name: e.sources[t].name,
				amount: O(Math.abs(n.amount), this.locale),
				dir: this.tr(n.amount > 0 ? "fq.too_high" : "fq.too_low"),
				part: this.tr(`fq.part.${n.part.replace(/^minus_/, "")}`)
			})}
        </p>`;
		})}
    </section>`;
	}
	safe(e) {
		try {
			return e();
		} catch (e) {
			return console.error("ZEPHYR: a diagnostics card could not be shown", e), C;
		}
	}
	async smallPowerDo(e) {
		if (!this.spBusy && this.smallPowerAct) {
			this.spBusy = !0;
			try {
				await this.smallPowerAct(e);
			} finally {
				this.spBusy = !1;
			}
		}
	}
	renderSmallPower(e) {
		let t = e.runs[0], n = e.passive && ["deliver", "charge"].some((t) => e.passive[t].some((e) => e.samples > 0)), r = e.running;
		return b`<section class="card smallp" aria-labelledby="sp-title">
      <h2 id="sp-title">${this.tr("sp.title")}</h2>
      ${r ? (() => {
			let e = ka(r, (this.spNow - this.spReadAt) / 1e3);
			return b`<div class="surow spread">
                  <span>
                    <b>${this.tr("sp.step", {
				n: r.step,
				of: r.of
			})}</b>
                    ·
                    ${r.pause ? this.tr("sp.pause_short") : this.spAsked(r.asked_w)}
                    ${e.stepLeft === null ? C : b` · <b class="spclock">${this.tr("sp.left_step", { t: Oa(e.stepLeft) })}</b>`}
                    · ${this.tr("sp.left_total", { t: Oa(e.totalLeft) })}
                  </span>
                  ${this.admin ? b`<button
                          type="button"
                          class="ghost small"
                          ?disabled=${this.spBusy}
                          @click=${() => void this.smallPowerDo({ kind: "stop" })}
                        >
                          ${this.tr("sp.stop")}
                        </button>` : C}
                </div>
                <div
                  class="subar"
                  role="progressbar"
                  aria-valuemin="0"
                  aria-valuemax="100"
                  aria-valuenow=${Math.round(e.progress * 100)}
                >
                  <i style=${`width:${(e.progress * 100).toFixed(1)}%`}></i>
                </div>
                <p class="splive">
                  ${r.pause ? this.tr("sp.pause") : this.tr("sp.live", {
				asked: `${Math.abs(r.asked_w)} W`,
				got: r.got_w === null ? "–" : `${D(Math.abs(Math.round(r.got_w)), this.locale, 0)} W`
			})}
                </p>`;
		})() : b`<p class="muted">${this.tr("sp.intro")}</p>
              ${(e.refused?.length ? e.refused : e.blocked)?.length ? b`<div class="note">
                      <b>${this.tr("sp.refused")}</b>
                      <div class="sprefuse">
                        ${(e.refused?.length ? e.refused : e.blocked ?? []).map((e) => b`<p>
                              ${this.tr(`sp.why.${e.code}`, { v: e.value === null || e.value === void 0 ? "" : D(Math.round(e.value), this.locale, 0) })}
                            </p>`)}
                      </div>
                    </div>` : C}
              ${this.admin ? b`<div class="surow">
                      <button
                        type="button"
                        class=${t ? "ghost" : "primary"}
                        ?disabled=${this.spBusy || !!e.blocked?.length}
                        @click=${() => void this.smallPowerDo({ kind: "start" })}
                      >
                        ${this.tr(t ? "sp.again" : "sp.start")}
                      </button>
                      <span class="muted small">${this.tr("sp.cost")}</span>
                    </div>` : C}`}
      ${t && !r ? this.renderSmallPowerRun(t) : C}
      ${n ? this.renderSmallPowerPassive(e) : C}
    </section>`;
	}
	spAsked(e) {
		return this.tr(e < 0 ? "sp.deliver_w" : "sp.charge_w", { w: Math.abs(e) });
	}
	renderSmallPowerRun(e) {
		let t = (e) => e === null ? "–" : `${D(Math.abs(Math.round(e)), this.locale, 0)} W`, n = e.proposal, r = n && (n.deliver !== null || n.charge !== null) ? [n.deliver === null ? this.tr("sp.prop_deliver_none") : this.tr("sp.prop_deliver", { w: n.deliver }), n.charge === null ? this.tr("sp.prop_charge_none") : this.tr("sp.prop_charge", { w: n.charge })].join(", ") + "." : null;
		return b`<h3>
        ${this.tr("sp.last", { when: this.when(e.end ?? e.start) })}
        ${e.status === "aborted" ? b`<span class="spbadge warn"
                >${this.tr(`sp.aborted.${e.reason ?? "stop"}`)}</span
              >` : b`<span class="spbadge">${this.tr("sp.done")}</span>`}
      </h3>
      ${e.steps.length ? b`<table class="sptable">
              <thead>
                <tr>
                  <th scope="col">${this.tr("sp.col_asked")}</th>
                  <th scope="col">${this.tr("sp.col_got")}</th>
                  <th scope="col">${this.tr("sp.col_ok")}</th>
                  <th scope="col">${this.tr("sp.col_eff")}</th>
                </tr>
              </thead>
              <tbody>
                ${e.steps.map((e) => {
			let n = Aa(e);
			return b`<tr>
                    <th scope="row">${this.spAsked(e.asked_w)}</th>
                    <td>${t(e.ac_w)}</td>
                    <td class=${n === !1 ? "warnc" : ""}>
                      ${n === null ? "–" : this.tr(n ? "sp.yes" : "sp.no")}
                    </td>
                    <td>
                      ${e.efficiency === null ? "–" : j(e.efficiency * 100, this.locale)}
                    </td>
                  </tr>`;
		})}
              </tbody>
            </table>` : C}
      ${r ? b`<p class="spprop">
              <b>${this.tr("sp.proposal")}</b> ${r}
            </p>` : e.status === "done" ? b`<p class="muted small">${this.tr("sp.no_proposal")}</p>` : C}`;
	}
	renderSmallPowerPassive(e) {
		let t = (t, n) => {
			let r = e.passive[t].find((e) => e.band === n);
			return r && r.samples > 0 ? b`<td class=${r.within < .8 ? "warnc" : ""}>
            ${this.tr("sp.band_cell", {
				n: r.samples,
				pct: Math.round(r.within * 100)
			})}
          </td>` : b`<td class="muted">–</td>`;
		}, n = ja.filter((t) => ["deliver", "charge"].some((n) => e.passive[n].some((e) => e.band === t && e.samples > 0)));
		return b`<h3>${this.tr("sp.passive")}</h3>
      <p class="muted small">${this.tr("sp.passive_intro")}</p>
      <table class="sptable">
        <thead>
          <tr>
            <th scope="col">${this.tr("sp.col_band")}</th>
            <th scope="col">${this.tr("sp.dir.deliver")}</th>
            <th scope="col">${this.tr("sp.dir.charge")}</th>
          </tr>
        </thead>
        <tbody>
          ${n.map((e) => b`<tr>
                <th scope="row">${e.replace("-", "–")} W</th>
                ${t("deliver", e)} ${t("charge", e)}
              </tr>`)}
        </tbody>
      </table>`;
	}
	async selfUseDo(e) {
		if (!this.selfBusy && this.selfUseAct) {
			this.selfBusy = !0, this.selfError = null;
			try {
				await this.selfUseAct(e);
			} catch (e) {
				this.selfError = e?.message ?? String(e);
			} finally {
				this.selfBusy = !1;
			}
		}
	}
	renderSelfUse(e) {
		let t = e.running, { result: n, attempt: r } = wa(e.last);
		return b`<section class="card selfuse" aria-labelledby="su-title">
      <h2 id="su-title">${this.tr("selfuse.title")}</h2>
      ${this.renderSelfUseUsed(e)}
      ${e.last?.reason === "no_data" ? b`<p class="note">${this.tr("selfuse.no_data")}</p>` : C}
      ${t ? this.renderSelfUseRunning(t) : C}
      ${n ? this.renderSelfUseResult(n) : C}
      ${r ? b`<p class="note">
              ${this.tr("selfuse.attempt", {
			reason: this.tr(Ta(r.stopped)),
			when: this.when(r.finished ?? r.started)
		})}
              ${n ? this.tr("selfuse.attempt_kept") : ""}
            </p>` : C}
      ${this.selfError ? b`<p class="note error" role="status">${this.tr("diag.failed", { error: this.selfError })}</p>` : C}
    </section>`;
	}
	renderSelfUseUsed(e) {
		if (!e.source) return C;
		if (e.source === "none") return b`<p class="suused none">${this.tr("selfuse.used_none")}</p>`;
		let t = `${Math.round(e.used_w ?? 0)} W`, n = e.method === "both", r = e.source === "measured" ? this.tr("selfuse.how_measured") : n ? this.tr("selfuse.how_both", {
			p: e.periods?.length ?? 0,
			d: (e.estimate_days ?? []).filter((e) => e.used !== !1).length,
			a: Math.round(e.anchors_w ?? 0),
			dw: Math.round(e.days_w ?? 0)
		}) : e.method === "days" ? this.tr("selfuse.how_days", { n: e.estimate_days?.length ?? 0 }) : this.tr("selfuse.how_anchors", { n: e.periods?.length ?? 0 }), i = (e.estimate_days ?? []).map((e) => b`<li class=${e.used === !1 ? "unused" : ""}>
          ${N(`${e.day}T12:00:00Z`, this.locale, this.timeZone)} ·
          ${this.tr("selfuse.day_row", {
			kwh: e.drain_kwh.toLocaleString(this.locale, { maximumFractionDigits: 2 }),
			h: e.hours.toLocaleString(this.locale)
		})}${e.recalibrated ? b` <small>${this.tr("selfuse.recalibrated")}</small>` : C}${e.used === !1 ? b` <small
                  >${this.tr(e.why === "first_day" || e.why === "outlier" ? `selfuse.not_counted_${e.why}` : "selfuse.not_counted")}</small
                >` : C}
        </li>`), a = (e.periods ?? []).map((e) => b`<li>
          ${this.when(e.start)} – ${this.when(e.end)} ·
          ${this.tr("selfuse.period_row", {
			h: Math.round(e.hours).toLocaleString(this.locale),
			w: Math.round(e.w)
		})}
          <small>${this.tr(`selfuse.period_${e.kind}`)}</small>
        </li>`), o = n ? [["selfuse.show_periods", a], ["selfuse.show_days", i]] : e.method === "days" ? [["selfuse.show_days", i]] : [["selfuse.show_periods", a]];
		return b`<p class="suused">
        ${this.tr("selfuse.used", { w: t })} <span class="muted">(${r})</span>
      </p>
      ${e.source === "estimated" ? o.filter(([, e]) => e.length).map(([e, t]) => b`<details class="suparts">
                    <summary>${this.tr(e)}</summary>
                    <ul>
                      ${t}
                    </ul>
                  </details>`) : C}`;
	}
	when(e) {
		return `${N(e, this.locale, this.timeZone)}, ${M(e, this.locale, this.timeZone)}`;
	}
	duration(e) {
		let t = xa(e), n = Math.floor(t / 60);
		return n ? this.tr("selfuse.hm", {
			h: n,
			m: t % 60
		}) : this.tr("selfuse.min", { n: t });
	}
	renderSelfUseRunning(e) {
		return b`<div class="phases">
        ${["standby", "awake"].map((t, n) => b`<div class=${e.phase === t ? "ph on" : "ph"}>
              <span>${this.tr("selfuse.phase_n", { n: n + 1 })}</span>
              <b>${this.tr(`selfuse.phase.${t}`)}</b>
            </div>`)}
      </div>
      <div class="surow spread">
        <span>
          ${this.tr("selfuse.left", {
			phase: this.duration(e.phase_left_s),
			total: this.duration(ya(e))
		})}
        </span>
        ${this.admin ? b`<button
                type="button"
                class="ghost small"
                ?disabled=${this.selfBusy}
                @click=${() => void this.selfUseDo({ kind: "stop" })}
              >
                ${this.tr("selfuse.stop_btn")}
              </button>` : C}
      </div>
      <div
        class="subar"
        role="progressbar"
        aria-valuemin="0"
        aria-valuemax="100"
        aria-valuenow=${Math.round(ba(e) * 100)}
      >
        <i style=${`width:${(ba(e) * 100).toFixed(1)}%`}></i>
      </div>
      <p class="muted small">
        ${this.tr("selfuse.started", { time: M(e.started, this.locale, this.timeZone) })}
      </p>`;
	}
	renderSelfUseResult(e) {
		let t = Object.keys(e.sets), n = Ea(t, this.setNumbers, this.setNames, this.tr("sets.set", { n: "" }).trim()), r = (e) => e === null ? "–" : `${D(Math.round(e), this.locale, 0)} W`, i = (e) => e === null ? "–" : `${D(e, this.locale, 1)} W`, a = this.when(e.finished ?? e.started);
		return b`${t.map((o) => {
			let s = e.sets[o];
			return b`<div class="suset">
        <h3>
          ${t.length > 1 ? this.tr("selfuse.set", {
				n: n[o],
				when: a
			}) : a}
        </h3>
        <p class="res">
          ${this.tr("selfuse.standby", { w: r(s.standby_w) })} ·
          ${this.tr("selfuse.awake", { w: r(s.awake_w) })}
          ${s.extra_awake_w === null ? C : b` · ${this.tr("selfuse.extra_pre")}
                  <span class="x"
                    >${this.tr("selfuse.extra", { w: r(s.extra_awake_w) })}</span
                  >
                  ${this.tr("selfuse.per_day", { kwh: D(Ca(s.extra_awake_w), this.locale, 1) })}`}
        </p>
        <p class="muted small">
          ${this.tr("selfuse.packs", {
				s: i(s.standby_packs_w),
				a: i(s.awake_packs_w)
			})}
        </p>
        ${Sa(s) ? b`<p class="warnl">${this.tr("selfuse.diverge")}</p>` : C}
      </div>`;
		})}`;
	}
	renderCounters(e) {
		if (!e.sets.length) return b`<h2 id="wr-title">${this.tr("diag.counters")}</h2>
        <p class="muted">${this.tr("diag.no_sets")}</p>`;
		let t = (e) => e == null ? "–" : new Intl.NumberFormat(this.locale).format(e);
		return b`<h2 id="wr-title">
        ${this.tr(e.shadow ? "diag.counters_shadow" : "diag.counters")}
      </h2>
      ${e.shadow ? b`<p class="note">${this.tr("diag.shadow_counts")}</p>` : C}
      <table>
        <thead>
          <tr>
            <th scope="col">${this.tr("diag.set")}</th>
            <th scope="col">${this.tr("diag.ram")}</th>
            <th scope="col">${this.tr("diag.flash")}</th>
            <th scope="col">${this.tr("diag.relay")}</th>
            <th scope="col">${this.tr("diag.failed_col")}</th>
          </tr>
        </thead>
        <tbody>
          ${e.sets.map((e) => b`<tr>
                  <th scope="row">${this.setNames[e.number] ?? e.number}</th>
                  <td>${t(e.ram_24h)}</td>
                  <td>${t(e.flash_24h)}</td>
                  <td>${t(e.relay_commanded_24h)}</td>
                  <td class=${e.failed_24h ? "bad" : ""}>${t(e.failed_24h)}</td>
                </tr>
                ${e.last_error ? b`<tr>
                        <td colspan="5" class="lasterror">
                          ${this.tr("diag.last_error", { error: e.last_error })}
                        </td>
                      </tr>` : C}`)}
        </tbody>
      </table>
      <p class="muted small">${this.tr("diag.counters_note")}</p>
      ${e.sets.map((e) => this.renderRelayDays(e))}`;
	}
	renderRelayDays(e) {
		let t = (e.days ?? []).slice(-7);
		if (!t.length) return C;
		let n = (e) => e == null ? "–" : String(e), r = this.setNames[e.number] ?? `${this.tr("diag.set")} ${e.number}`;
		return b`<h3 class="rdh">
        ${this.tr("diag.relay_days", { set: r })}
      </h3>
      <table class="rdays">
        <thead>
          <tr>
            <th scope="col">${this.tr("diag.day")}</th>
            ${Ji.map((e) => b`<th scope="col" title=${this.tr(`diag.cause_${e}_tip`)}>
                  ${this.tr(`diag.cause_${e}`)}
                </th>`)}
            <th scope="col" title=${this.tr("diag.relay_total_tip")}>
              ${this.tr("diag.relay_total")}
            </th>
          </tr>
        </thead>
        <tbody>
          ${t.slice().reverse().map((e) => b`<tr>
                  <th scope="row">
                    ${N(e.day + "T12:00:00", this.locale, this.timeZone)}
                  </th>
                  ${Xi(e).slice(0, -1).map((e) => b`<td>${n(e)}</td>`)}
                  <td class=${Yi(e) ? "bad" : ""}>
                    ${n(Xi(e).at(-1))}${Yi(e) ? b` <span title=${this.tr("diag.relay_mismatch", { n: 100 })}>!</span>` : C}
                  </td>
                </tr>`)}
        </tbody>
      </table>
      ${t.some(Yi) ? b`<p class="warnl small">
              ${this.tr("diag.relay_mismatch", { n: 100 })}
            </p>` : C}`;
	}
	renderPeaks(e) {
		let t = new Intl.DateTimeFormat("en-CA", { timeZone: this.timeZone }).format(/* @__PURE__ */ new Date()), n = ea(e, t), r = Math.max(.05, ...e.map((e) => e.kwh)), i = (e) => A(e, this.locale, 2);
		return b`<section class="card" aria-labelledby="pk-title">
      <div class="head">
        <h2 id="pk-title">${this.tr("diag.peaks_title")}</h2>
        <button
          type="button"
          class="ghost small info"
          aria-expanded=${this.peakInfo ? "true" : "false"}
          @click=${() => this.peakInfo = !this.peakInfo}
        >
          i
        </button>
      </div>
      ${this.peakInfo ? b`<p class="note">${this.tr("diag.peaks_info")}</p>` : C}
      <p>
        ${this.tr("diag.peaks_line", {
			today: i(n.today?.kwh ?? 0),
			n: n.today?.holds ?? 0,
			mean: n.mean === null ? "–" : i(n.mean)
		})}
      </p>
      ${e.length ? b`<div
              class="pbars"
              role="img"
              aria-label=${this.tr("diag.peaks_bars")}
            >
              ${e.map((e) => b`<div
                    class="pb"
                    title=${`${e.day}: ${i(e.kwh)} (${e.holds}×)`}
                  >
                    <i
                      class=${e.day === t ? "today" : ""}
                      style="height:${Math.max(2, e.kwh / r * 100)}%"
                    ></i>
                    <span
                      >${new Intl.DateTimeFormat(this.locale, {
			day: "numeric",
			timeZone: "UTC"
		}).format(/* @__PURE__ */ new Date(`${e.day}T12:00:00Z`))}</span
                    >
                  </div>`)}
            </div>` : C}
      <p class="muted small">${this.tr("diag.peaks_note")}</p>
    </section>`;
	}
	renderAppliances(e) {
		return b`<section class="card" aria-labelledby="ap-title">
      <h2 id="ap-title">${this.tr("diag.appl_title")}</h2>
      ${e.appliances.length ? b`<ul class="appl">
              ${e.appliances.map((e) => this.applianceRow(e))}
            </ul>` : b`<p class="muted">${this.tr("diag.appl_empty")}</p>`}
    </section>`;
	}
	applianceRow(e) {
		let t = Math.floor(e.minutes / 60), n = e.minutes % 60, r = t ? `${t} ${this.uiLang === "nl" ? "u" : "h"}${n ? ` ${n} min` : ""}` : `${n} min`, i = [
			e.profile === "learned" ? this.tr("diag.appl_learned", { n: e.runs_seen }) : this.tr("diag.appl_default"),
			this.tr("diag.appl_per_run", {
				kwh: A(e.kwh, this.locale, 2),
				time: r
			}),
			this.tr(e.plug ? "diag.appl_plug" : "diag.appl_noplug")
		];
		return b`<li>
      <div class="ahead">
        <b>${e.name}</b>
        <span class="muted small"
          >${this.tr(`diag.kind_${wn(e.kind)}`)}</span
        >
        ${[
			"dishwasher",
			"washer",
			"dryer_condenser",
			"dryer_heat_pump"
		].includes(e.kind) ? b`<button
                type="button"
                class=${this.kindTip === e.id ? "info on" : "info"}
                aria-expanded=${this.kindTip === e.id ? "true" : "false"}
                aria-label=${this.tr("diag.appl_kind_more")}
                @click=${() => this.kindTip = this.kindTip === e.id ? null : e.id}
              >
                i
              </button>` : C}
        ${e.running ? b`<span class="chip on">${this.tr("diag.appl_running")}</span>` : C}
      </div>
      <p class="muted small">${i.join(" · ")}</p>
      ${this.kindTip === e.id ? b`<p class="more small" role="note">${this.tr("diag.appl_kind_tip")}</p>` : C}
      ${e.base_load ? b`<p class="note small">${this.tr("diag.appl_base_load")}</p>` : C}
      ${e.profile_w && e.profile_w.length ? this.profileChart(e.profile_w) : C}
      ${this.applianceRuns(e)}
    </li>`;
	}
	applianceRuns(e) {
		let t = (e.runs ?? []).slice().reverse();
		if (!t.length && !e.base_w) return C;
		let n = this.runsOpen.has(e.id), r = n ? t : t.slice(0, 5), i = (e) => `${new Intl.NumberFormat(this.locale).format(Math.round(e))} W`;
		return b`${t.length ? b`<table class="aruns">
            <thead>
              <tr>
                <th scope="col">${this.tr("diag.run_start")}</th>
                <th scope="col">${this.tr("diag.run_minutes")}</th>
                <th scope="col">kWh</th>
                <th scope="col">${this.tr("diag.run_peak")}</th>
                <th scope="col">${this.tr("diag.run_counts")}</th>
              </tr>
            </thead>
            <tbody>
              ${r.map((e) => b`<tr class=${e.counted ? "" : "off"}>
                    <td>
                      ${N(e.start, this.locale, this.timeZone)}
                      ${M(e.start, this.locale, this.timeZone)}
                    </td>
                    <td>
                      ${e.minutes}
                      min${e.merged ? b` <span class="tag"
                              >${this.tr("diag.run_merged", { n: e.merged })}</span
                            >` : C}
                    </td>
                    <td>${A(e.kwh, this.locale, 2)}</td>
                    <td>${i(e.peak_w)}</td>
                    <td>
                      ${e.counted ? this.tr("diag.run_counted") : b`${this.tr("diag.run_not_counted")}<br /><span
                                class="muted small"
                                >${this.tr(`diag.run_reason_${e.reason ?? "other"}`)}</span
                              >`}
                    </td>
                  </tr>`)}
            </tbody>
          </table>` : C}
    ${t.length > 5 ? b`<button
            type="button"
            class="link small"
            @click=${() => {
			let t = new Set(this.runsOpen);
			n ? t.delete(e.id) : t.add(e.id), this.runsOpen = t;
		}}
          >
            ${this.tr(n ? "diag.runs_less" : "diag.runs_all", { n: t.length })}
          </button>` : C}
    ${e.base_w && e.base_w > 0 ? b`<p class="muted small">
            ${this.tr("diag.appl_base_w", { w: i(e.base_w) })}
          </p>` : C}`;
	}
	profileChart(e) {
		let t = Math.max(100, ...e), n = e.length, r = e.map((e, r) => `${(r / Math.max(1, n - 1) * 300).toFixed(1)},${(60 - e / t * 56).toFixed(1)}`).join(" ");
		return b`<svg
        class="aprof"
        viewBox="0 0 300 64"
        preserveAspectRatio="none"
        role="img"
        aria-label=${this.tr("diag.appl_chart", { max: Math.round(t) })}
      >
        <polygon points=${`0,60 ${r} 300,60`} class="area"></polygon>
        <polyline points=${r} class="line"></polyline>
      </svg>
      <div class="aaxis muted small">
        <span>0</span
        ><span>${this.tr("diag.appl_max", { w: Math.round(t) })}</span
        ><span>${Math.round(n)} min</span>
      </div>`;
	}
	renderEnergy(e) {
		let t = (e) => e === void 0 ? "–" : new Intl.NumberFormat(this.locale, {
			minimumFractionDigits: 2,
			maximumFractionDigits: 2
		}).format(e), n = (e) => new Date(e).toLocaleString(this.locale, {
			day: "numeric",
			month: "short",
			hour: "2-digit",
			minute: "2-digit",
			timeZone: this.timeZone
		}), r = (e) => e < 120 ? `${Math.round(e)} s` : e < 7200 ? `${Math.round(e / 60)} min` : `${(e / 3600).toLocaleString(this.locale, { maximumFractionDigits: 1 })} h`, i = $i(e), a = this.allGapsOpen ? i : i.slice(0, Fa), o = e.sets.length > 1;
		return b`<section class="card" aria-labelledby="en-title">
      <div>
        <h2 id="en-title">${this.tr("diag.energy_title")}</h2>
        <p class="muted">${this.tr("diag.energy_sub")}</p>
      </div>
      <table>
        <thead>
          <tr>
            <th scope="col">${this.tr("diag.set")}</th>
            ${Zi.map((e) => b`<th scope="col">${this.tr(`diag.energy_${e}`)}</th>`)}
            <th scope="col">${this.tr("diag.energy_estimated")}</th>
            <th scope="col">${this.tr("diag.energy_failed")}</th>
          </tr>
        </thead>
        <tbody>
          ${e.sets.map((e, r) => {
			let i = Qi(e);
			return b`<tr>
                <th scope="row">
                  ${this.setNames[e.set ?? r + 1] ?? e.set ?? r + 1}
                </th>
                ${Zi.map((n) => b`<td>${t(e.kwh[n])}</td>`)}
                <td>
                  ${t(i.kwh)}${i.share !== null && i.kwh > 0 ? b` <span class="muted">(${j(i.share * 100, this.locale)})</span>` : C}
                </td>
                <td class=${e.failed_reads ? "bad" : ""}>${e.failed_reads}</td>
              </tr>
              ${e.open_gap ? b`<tr>
                      <td colspan="6" class="lasterror">
                        ${this.tr(e.open_gap.restart ? "diag.energy_open_restart" : "diag.energy_open", { since: n(e.open_gap.start) })}
                      </td>
                    </tr>` : C}`;
		})}
          ${o ? b`<tr class="total">
                  <th scope="row">${this.tr("diag.energy_total")}</th>
                  ${Zi.map((n) => b`<td>${t(e.totals[n])}</td>`)}
                  <td></td>
                  <td></td>
                </tr>` : C}
        </tbody>
      </table>
      <h3>${this.tr("diag.energy_gaps")}</h3>
      ${a.length ? b`<ul class="gaps">
                ${a.map((e) => b`<li>
                      <span class="when"
                        >${n(e.start)} ·
                        ${r(e.seconds)}${o ? b` · ${ta(e.set, this.uiLang, this.setNames)}` : C}</span
                      >
                      <span
                        >${this.tr(`diag.energy_m_${[
			"none",
			"interpolate",
			"soc"
		].includes(e.method) ? e.method : "none"}`)}${e.restart ? ` · ${this.tr("diag.energy_restart")}` : ""}</span
                      >
                      <span class="muted"
                        >${Object.entries(e.kwh).filter(([e]) => Zi.includes(e)).map(([e, n]) => `${this.tr(`diag.energy_${e}`).toLowerCase()} ${t(n)} kWh`).join(" · ") || this.tr("diag.energy_nothing")}</span
                      >
                    </li>`)}
              </ul>
              ${i.length > Fa ? b`<button
                      type="button"
                      class="linkish"
                      aria-expanded=${this.allGapsOpen ? "true" : "false"}
                      @click=${() => this.allGapsOpen = !this.allGapsOpen}
                    >
                      ${this.allGapsOpen ? this.tr("diag.energy_gaps_less") : this.tr("diag.energy_gaps_all", { n: i.length })}
                    </button>` : C}` : b`<p class="muted">${this.tr("diag.energy_no_gaps")}</p>`}
      <p class="muted small">${this.tr("diag.energy_note")}</p>
    </section>`;
	}
	renderCheck(e) {
		let t = [
			"load",
			"solar",
			"import",
			"export",
			"cost"
		], n = (e, t, n = !1) => {
			let r = n && t > 0 ? "+" : t < 0 ? "−" : "", i = Math.abs(t);
			return e === "cost" ? `${r}€ ${new Intl.NumberFormat(this.locale, {
				minimumFractionDigits: 2,
				maximumFractionDigits: 2
			}).format(i)}` : `${r}${new Intl.NumberFormat(this.locale, {
				minimumFractionDigits: 1,
				maximumFractionDigits: 1
			}).format(i)} kWh`;
		}, r = e.days.filter((e) => e[this.metric]), i = Math.max(.1, ...r.flatMap((e) => [e[this.metric]?.expected ?? 0, e[this.metric]?.actual ?? 0].map(Math.abs))), a = (e) => this.checkDay(e);
		return b`<section class="card check" aria-labelledby="pc-title">
      <h2 id="pc-title">${this.tr("diag.check_title")}</h2>
      <p class="muted">
        ${this.tr("diag.check_intro", { n: e.summary.days })}
      </p>
      ${e.summary.days === 0 ? b`<p class="note">${this.tr("diag.check_none")}</p>` : b`<table class="ctable">
                <thead>
                  <tr>
                    <th scope="col"></th>
                    <th scope="col">${this.tr("diag.check_expected")}</th>
                    <th scope="col">${this.tr("diag.check_actual")}</th>
                    <th scope="col">${this.tr("diag.check_diff")}</th>
                    <th scope="col">${this.tr("diag.check_daily")}</th>
                  </tr>
                </thead>
                <tbody>
                  ${t.map((t) => {
			let r = e.summary[t];
			if (!r) return C;
			let i = pa(r);
			return b`<tr
                      class=${t === this.metric ? "on" : ""}
                      @click=${() => this.metric = t}
                    >
                      <th scope="row">
                        <button
                          type="button"
                          class="linkish"
                          aria-pressed=${t === this.metric ? "true" : "false"}
                        >
                          ${this.tr(`diag.m_${t}`)}
                        </button>
                      </th>
                      <td>${n(t, r.expected)}</td>
                      <td>${n(t, r.actual)}</td>
                      <td
                        class=${i !== null && Math.abs(i) > .15 ? "warnc" : ""}
                      >
                        ${n(t, r.diff, !0)}${i === null ? C : b` <small>(${i > 0 ? "+" : "−"}${Math.round(Math.abs(i) * 100)} %)</small>`}
                      </td>
                      <td>
                        ${r.mean_abs_day === void 0 ? "–" : n(t, r.mean_abs_day)}
                      </td>
                    </tr>`;
		})}
                </tbody>
              </table>
              <h3>
                ${this.tr("diag.check_per_day", { metric: this.tr(`diag.m_${this.metric}`).toLowerCase() })}
              </h3>
              <div
                class="cbars"
                role="img"
                aria-label=${this.tr("diag.check_per_day", { metric: this.tr(`diag.m_${this.metric}`) })}
              >
                ${r.map((e) => {
			let t = e[this.metric], r = e.quarters < e.of - 4;
			return b`<div
                    class="cday"
                    title=${`${a(e.date)}: ${this.tr("diag.check_expected").toLowerCase()} ${n(this.metric, t.expected)}, ${this.tr("diag.check_actual").toLowerCase()} ${n(this.metric, t.actual)}${r ? ` (${this.tr("diag.check_partial", {
				n: e.quarters,
				of: e.of
			})})` : ""}`}
                  >
                    <div class="cpair">
                      <i
                        class="exp"
                        style=${`height:${Math.abs(t.expected) / i * 100}%`}
                      ></i>
                      <i
                        class=${r ? "act part" : "act"}
                        style=${`height:${Math.abs(t.actual) / i * 100}%`}
                      ></i>
                    </div>
                    <span>${a(e.date)}</span>
                  </div>`;
		})}
              </div>
              <div class="plegend">
                <span
                  ><i class="sw exp"></i>${this.tr("diag.check_expected")}</span
                >
                <span
                  ><i class="sw act"></i>${this.tr("diag.check_actual")}</span
                >
              </div>
              ${this.safe(() => this.renderExecution(e, a))}`}
    </section>`;
	}
	checkDay(e) {
		return new Intl.DateTimeFormat(this.locale, {
			weekday: "short",
			day: "numeric",
			timeZone: "UTC"
		}).format(/* @__PURE__ */ new Date(`${e}T12:00:00Z`));
	}
	renderConsumersCard(e) {
		if (e.summary.days === 0) return C;
		let t = this.renderConsumers(e, (e) => this.checkDay(e));
		return t === C ? C : b`<section class="card cons" aria-labelledby="cons-title">
      ${t}
    </section>`;
	}
	renderConsumers(e, t) {
		let n = e.summary.consumers ?? {}, r = [.../* @__PURE__ */ new Set([...Object.keys(n), ...e.days.flatMap((e) => (e.consumers ?? []).map((e) => e.id))])];
		if (!r.length) return C;
		let i = (e, t = !1) => e == null ? "–" : `${t && e > 0 ? "+" : e < 0 ? "−" : ""}${new Intl.NumberFormat(this.locale, {
			minimumFractionDigits: 1,
			maximumFractionDigits: 1
		}).format(Math.abs(e))} kWh`, a = (t) => e.days.flatMap((e) => e.consumers ?? []).find((e) => e.id === t)?.kind ?? "airco", o = (t) => e.summary.consumer_names?.[t] || at(a(t), this.uiLang), s = e.days.filter((e) => e.consumers?.length).slice(-7).reverse();
		return b`<h2 id="cons-title">${this.tr("diag.cons_title")}</h2>
      <p class="muted small">${this.tr("diag.cons_intro")}</p>
      <table class="ctable">
        <thead>
          <tr>
            <th scope="col"></th>
            <th scope="col">${this.tr("diag.check_expected")}</th>
            <th scope="col">${this.tr("diag.check_actual")}</th>
            <th scope="col">${this.tr("diag.check_diff")}</th>
            <th scope="col">${this.tr("diag.check_daily")}</th>
          </tr>
        </thead>
        <tbody>
          ${r.map((e) => {
			let t = n[e], r = t && Math.abs(t.expected) >= .05 ? t.diff / t.expected : null;
			return b`<tr>
              <th scope="row">
                ${o(e)}${t ? b` <small class="muted"
                        >${this.tr("diag.cons_days", { n: t.days })}</small
                      >` : C}
              </th>
              <td>${i(t?.expected)}</td>
              <td>${i(t?.actual)}</td>
              <td class=${r !== null && Math.abs(r) > .15 ? "warnc" : ""}>
                ${t ? i(t.diff, !0) : "–"}${r === null ? C : b` <small
                        >(${r > 0 ? "+" : "−"}${Math.round(Math.abs(r) * 100)}
                        %)</small
                      >`}
              </td>
              <td>${t ? i(t.mean_abs_day) : "–"}</td>
            </tr>`;
		})}
        </tbody>
      </table>
      ${s.length ? b`<details class="suparts">
              <summary>${this.tr("diag.cons_per_day")}</summary>
              <ul>
                ${s.flatMap((e) => (e.consumers ?? []).map((n) => b`<li>
                        <b>${t(e.date)}</b> ·
                        ${r.length > 1 ? b`${o(n.id)} · ` : C}
                        ${this.tr("diag.cons_row", {
			exp: i(n.expected),
			act: i(n.actual)
		})}${n.degree_days === void 0 ? C : b` <small
                                >${this.tr("diag.cons_dd", { n: new Intl.NumberFormat(this.locale, { maximumFractionDigits: 1 }).format(n.degree_days) })}</small
                              >`}
                      </li>`))}
              </ul>
            </details>` : C}`;
	}
	renderExecution(e, t) {
		let n = e.days.filter((e) => e.actions || e.plan_changed).slice(-7).reverse();
		if (!n.length) return C;
		let r = this.allExecOpen ? n : n.slice(0, Ia), i = (e) => e >= 90 ? this.tr("diag.exec_min", { n: Math.round(e / 60) }) : `${Math.round(e)} s`, a = (e) => {
			let t = `diag.exec_why.${e}`, n = this.tr(t);
			return n === t ? e : n;
		};
		return b`<h3>${this.tr("diag.exec_title")}</h3>
      <ul class="exec" role="list">
        ${r.map((e) => b`<li>
              <b>${t(e.date)}</b>${e.against_twin ? b` <span
                      class="tag"
                      title=${this.tr("diag.exec_twin_tip")}
                      >${this.tr("diag.exec_twin")}</span
                    >` : C}
              ${la.map((t) => {
			let n = da(e, t);
			if (!n) return C;
			let r = Object.entries(n.why).slice(0, 3).map(([e, t]) => `${a(e)} ${i(t)}`).join(", ");
			return b`<span class="erow"
                  >${this.tr(`action.${t}`)}:
                  ${this.tr("diag.exec_quarters", { n: n.quarters })}${n.not_executed ? b`,
                          <span class="warnc"
                            >${this.tr("diag.exec_missed", { n: n.not_executed })}</span
                          >${r ? ` (${r})` : ""}` : ""}</span
                >`;
		})}
              ${e.plan_changed ? b`<span class="erow muted"
                      >${this.tr("diag.exec_changed", { n: e.plan_changed.quarters })}${(() => {
			let t = Object.entries(e.plan_changed.how).slice(0, 3).map(([e, t]) => {
				let [n, r] = fa(e), i = (e) => {
					let t = `action.${e}`, n = this.tr(t);
					return n === t ? e : n;
				};
				return `${i(n)} → ${i(r)} ${t}`;
			}).join(", ");
			return t ? ` (${t})` : "";
		})()}${(() => {
			let t = Object.entries(e.plan_changed.why ?? {}).filter(([e]) => e !== "unknown").slice(0, 3).map(([e, t]) => {
				let n = `diag.changed_why.${e}`, r = this.tr(n);
				return `${r === n ? e : r} ${t}`;
			}).join(", ");
			return t ? ` · ${this.tr("diag.changed_by", { why: t })}` : "";
		})()}</span
                    >` : C}
            </li>`)}
      </ul>
      ${n.length > Ia ? b`<button
              type="button"
              class="linkish"
              aria-expanded=${this.allExecOpen ? "true" : "false"}
              @click=${() => this.allExecOpen = !this.allExecOpen}
            >
              ${this.allExecOpen ? this.tr("diag.energy_gaps_less") : this.tr("diag.exec_all", { n: n.length })}
            </button>` : C}`;
	}
	renderProfile(e) {
		let t = e[this.dayKind], n = ca(t), r = (e, t = 1) => new Intl.NumberFormat(this.locale, {
			minimumFractionDigits: t,
			maximumFractionDigits: t
		}).format(e), i = t.airco.some((e) => e > 0) || e.workday.airco.some((e) => e > 0);
		return b`<section class="card profile" aria-labelledby="profile-title">
      <div class="head">
        <h2 id="profile-title">${this.tr("diag.profile")}</h2>
        <div class="tabs" role="group">
          ${["workday", "weekend"].map((e) => b`<button
                type="button"
                class=${this.dayKind === e ? "on" : ""}
                aria-pressed=${this.dayKind === e ? "true" : "false"}
                @click=${() => this.dayKind = e}
              >
                ${this.tr(`diag.${e}`)}
              </button>`)}
        </div>
      </div>
      <p class="muted">
        ${this.tr("diag.profile_source", {
			source: e.source,
			hours: e.hours
		})}
      </p>
      ${n.learned === 0 ? b`<p class="note">
              ${this.tr(`diag.profile_empty_${this.dayKind}`, { mean: r(e.mean, 2) })}
            </p>` : b`<p class="sum">
                ${this.tr("diag.profile_total", { kwh: r(n.total) })}${i ? b` · ${this.tr("diag.profile_airco", { kwh: r(n.aircoTotal) })}` : C}
              </p>
              <div
                class="pchart"
                role="img"
                aria-label=${this.tr("diag.profile_total", { kwh: r(n.total) })}
              >
                <div class="paxis">
                  <span>${r(n.top)}</span><span>0</span>
                </div>
                <div class="pbars">
                  ${t.house.map((e, i) => {
			let a = t.airco[i] ?? 0;
			return b`<div
                      class=${t.counts[i] >= t.min_count ? "pcol" : "pcol none"}
                      title=${this.tr("diag.profile_hour", {
				hour: i,
				house: r(e, 2),
				airco: r(a, 2),
				n: t.counts[i]
			})}
                    >
                      ${a > 0 ? b`<i class="air" style="height:${a / n.top * 100}%"></i>` : C}
                      <i
                        class="house"
                        style="height:${e / n.top * 100}%"
                      ></i>
                    </div>`;
		})}
                </div>
                <div class="pticks">
                  ${[
			0,
			6,
			12,
			18,
			23
		].map((e) => b`<span style="left:${(e + .5) / 24 * 100}%">${String(e).padStart(2, "0")}</span>`)}
                </div>
              </div>
              <div class="plegend">
                <span
                  ><i class="sw house"></i
                  >${this.tr("diag.profile_house")}</span
                >
                ${i ? b`<span><i class="sw air"></i>${this.tr("diag.profile_airco_legend")}</span>` : C}
                <span
                  ><i class="sw house faint"></i
                  >${this.tr("diag.profile_learned", {
			n: n.learned,
			mean: r(e.mean, 2)
		})}</span
                >
              </div>`}
    </section>`;
	}
	renderEvents(e) {
		if (!e.events.length) return b`<p class="muted">${this.tr("diag.no_events")}</p>`;
		let t = (/* @__PURE__ */ new Date()).toISOString();
		return b`<ol>
      ${e.events.map((e) => {
			let n = aa(e), r = P(e.time, t, this.timeZone) ? M(e.time, this.locale, this.timeZone) : `${N(e.time, this.locale, this.timeZone)} ${M(e.time, this.locale, this.timeZone)}`;
			return b`<li>
          <time datetime=${e.time}>${r}</time>
          <span class="kind k-${n}">${this.tr(`diag.kind.${n}`)}</span>
          <span class="text"
            >${na(e, this.uiLang, this.locale, this.setNames)}</span
          >
        </li>`;
		})}
    </ol>`;
	}
	static {
		this.styles = u`
    :host {
      display: block;
      color: var(--z-text);
      font-family: var(--z-font);
    }
    .layout {
      display: flex;
      flex-direction: column;
      gap: 16px;
    }
    .g2 {
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
      gap: 16px;
      /* Each card as high as its content: no stretched empty space next to a long neighbour. */
      align-items: start;
    }
    .col {
      display: flex;
      flex-direction: column;
      gap: 16px;
      min-width: 0;
    }
    h2.sec {
      margin: 10px 0 -6px;
      font-family: var(--z-font);
      font-size: 12px;
      font-weight: 600;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: var(--z-muted);
    }
    .linkish {
      align-self: flex-start;
      background: none;
      border: 0;
      padding: 6px 0;
      min-height: 0;
      color: var(--z-text);
      font: inherit;
      font-size: 13px;
      font-weight: 600;
      text-decoration: underline;
      cursor: pointer;
    }
    .card {
      background: var(--z-card);
      border: 1px solid var(--z-border);
      border-radius: 16px;
      padding: 20px 24px;
      min-width: 0;
      box-sizing: border-box;
    }
    .tools {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 12px 24px;
    }
    .tools .intro {
      flex: 1 1 360px;
    }
    .tools .note {
      flex-basis: 100%;
    }
    .check {
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .ctable td,
    .ctable th {
      padding: 8px 6px;
    }
    .ctable tbody tr {
      cursor: pointer;
    }
    .ctable tr.on {
      background: var(--z-info-bg);
    }
    .ctable small {
      color: var(--z-muted);
      font-weight: 400;
    }
    .warnc {
      color: var(--z-warn-text);
      font-weight: 700;
    }
    .linkish {
      min-height: 0;
      padding: 0;
      border: 0;
      background: none;
      color: inherit;
      font: inherit;
      font-weight: 600;
      cursor: pointer;
    }
    .cbars {
      display: flex;
      gap: 6px;
      height: 130px;
      align-items: stretch;
    }
    .cday {
      flex: 1 1 0;
      display: flex;
      flex-direction: column;
      gap: 4px;
      min-width: 0;
    }
    .cday span {
      font-size: 10px;
      color: var(--z-muted);
      text-align: center;
      white-space: nowrap;
      overflow: hidden;
    }
    .cpair {
      flex: 1;
      display: flex;
      align-items: flex-end;
      gap: 2px;
      border-bottom: 1px solid var(--z-border);
    }
    .cpair i {
      flex: 1;
      border-radius: 2px 2px 0 0;
    }
    i.exp,
    .sw.exp {
      background: transparent;
      border: 2px dashed var(--z-muted);
      border-bottom: 0;
      box-sizing: border-box;
    }
    i.act,
    .sw.act {
      background: var(--z-charge);
    }
    i.act.part {
      opacity: 0.45;
    }
    .selfuse {
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    .selfuse p {
      margin: 0;
    }
    .surow {
      display: flex;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
      font-size: 14px;
    }
    .surow.spread {
      justify-content: space-between;
    }
    .lab {
      font-size: 12px;
      color: var(--z-muted);
    }
    .suused {
      margin: 0 0 8px;
      font-weight: 600;
    }
    .suused.none {
      font-weight: 400;
    }
    .suused .muted {
      font-weight: 400;
    }
    .suparts {
      margin: 0 0 10px;
      font-size: 13px;
      color: var(--z-muted);
    }
    .suparts summary {
      cursor: pointer;
    }
    .suparts ul {
      margin: 6px 0 0;
      padding-left: 18px;
    }
    .suparts li.unused {
      opacity: 0.6;
    }
    .phases {
      display: flex;
      gap: 8px;
    }
    .ph {
      flex: 1;
      padding: 8px 10px;
      border: 1px solid transparent;
      border-radius: 8px;
      background: var(--z-track);
      color: var(--z-muted);
      font-size: 13px;
    }
    .ph b {
      display: block;
      color: var(--z-text);
      font-size: 15px;
    }
    .ph.on {
      background: var(--z-info-bg);
      border-color: var(--z-charge);
      color: var(--z-text);
    }
    .smallp h3 {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }
    .spbadge {
      font-size: 12px;
      font-weight: 600;
      padding: 2px 8px;
      border-radius: 999px;
      background: var(--z-track);
    }
    .spbadge.warn {
      background: var(--z-warn-bg);
      color: var(--z-warn-text);
    }
    .sptable {
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
      font-variant-numeric: tabular-nums;
    }
    .sptable th,
    .sptable td {
      padding: 5px 6px;
      text-align: right;
      border-bottom: 1px solid var(--z-border);
    }
    .sptable th:first-child {
      text-align: left;
      font-weight: 500;
    }
    .sptable thead th {
      color: var(--z-muted);
      font-weight: 500;
    }
    .spprop {
      margin: 10px 0 0;
    }
    .spclock {
      font-variant-numeric: tabular-nums;
    }
    .subar i {
      transition: width 1s linear;
    }
    .splive {
      margin: 8px 0 0;
      font-variant-numeric: tabular-nums;
    }
    .sprefuse p {
      margin: 4px 0 0;
    }
    .sprefuse p::before {
      content: "· ";
    }
    .smallp h3 {
      margin-top: 16px;
    }
    .sppass {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 8px 16px;
      font-size: 13px;
    }
    .sppass ul {
      margin: 4px 0 0;
      padding-left: 18px;
    }
    .subar {
      height: 6px;
      border-radius: 3px;
      background: var(--z-track);
      overflow: hidden;
    }
    .subar i {
      display: block;
      height: 100%;
      background: var(--z-charge);
    }
    .suset + .suset {
      border-top: 1px solid var(--z-border);
      padding-top: 8px;
    }
    .suset h3 {
      margin: 0 0 2px;
      font-size: 13px;
      font-weight: 600;
      color: var(--z-muted);
    }
    .selfuse .res {
      font-size: 15px;
      font-weight: 600;
    }
    .res .x {
      color: var(--z-warn-text);
    }
    table.rdays,
    table.aruns {
      margin-top: 6px;
      font-size: 12.5px;
    }
    table.aruns td:first-child,
    table.aruns th:first-child,
    table.aruns td:last-child,
    table.aruns th:last-child {
      text-align: left;
    }
    .ahead button.info {
      width: 22px;
      min-width: 22px;
      height: 22px;
      font-size: 11px;
    }
    button.link {
      background: none;
      border: 0;
      padding: 4px 0;
      color: var(--z-accent);
      cursor: pointer;
      font: inherit;
    }
    table.aruns tr.off td {
      color: var(--z-muted);
    }
    h3.rdh {
      margin: 16px 0 2px;
      font-size: 13px;
    }
    p.more {
      margin: 4px 0;
      padding: 8px 12px;
      border-radius: 10px;
      background: var(--z-info-bg);
    }
    .warnl {
      font-size: 12px;
      color: var(--z-warn-text);
    }
    .profile {
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .fqt {
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
      font-variant-numeric: tabular-nums;
    }
    .fqt th,
    .fqt td {
      padding: 5px 8px;
      text-align: right;
      border-top: 1px solid var(--z-border);
    }
    .fqt th {
      color: var(--z-muted);
      font-weight: 500;
    }
    .fqt td:first-child,
    .fqt th:first-child {
      text-align: left;
      color: var(--z-muted);
    }
    .fqt td.best {
      color: var(--z-good-text, #8fd19e);
      font-weight: 600;
    }
    .fqpick {
      margin: 10px 0 0;
      font-size: 13px;
    }
    .fq .warnline {
      margin: 10px 0 0;
      padding: 7px 10px;
      border-left: 3px solid var(--z-warn, #e3a86b);
      border-radius: 4px;
      background: rgba(227, 168, 107, 0.12);
      font-size: 12.5px;
    }
    .tabs {
      display: inline-flex;
      padding: 3px;
      border-radius: 999px;
      background: var(--z-track);
    }
    .tabs button {
      min-height: 32px;
      padding: 0 12px;
      border: 0;
      border-radius: 999px;
      background: transparent;
      color: var(--z-text);
      font-weight: 500;
    }
    .tabs button.on {
      background: var(--z-text);
      color: var(--z-on-text);
      font-weight: 600;
    }
    .sum {
      margin: 0;
      font-size: 14px;
      font-weight: 600;
    }
    .pchart {
      position: relative;
      height: 150px;
      margin: 6px 0 28px 40px;
    }
    .paxis {
      position: absolute;
      left: -40px;
      top: -6px;
      bottom: -6px;
      width: 34px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      align-items: flex-end;
      font-size: 11px;
      color: var(--z-muted);
    }
    .pbars {
      display: flex;
      align-items: flex-end;
      gap: 3px;
      height: 100%;
      border-bottom: 1px solid var(--z-border);
    }
    .pcol {
      flex: 1 1 0;
      height: 100%;
      display: flex;
      flex-direction: column;
      justify-content: flex-end;
    }
    .pcol i {
      display: block;
      width: 100%;
    }
    .pcol .house {
      background: var(--z-charge);
      border-radius: 0 0 2px 2px;
    }
    .pcol .air {
      background: repeating-linear-gradient(
        45deg,
        var(--z-deliver) 0 2px,
        transparent 2px 5px
      );
      border: 1px solid var(--z-deliver);
      border-bottom: 0;
      box-sizing: border-box;
      border-radius: 2px 2px 0 0;
    }
    .pcol.none i {
      opacity: 0.35;
    }
    .pticks {
      position: absolute;
      left: 0;
      right: 0;
      bottom: -18px;
      font-size: 11px;
      color: var(--z-muted);
    }
    .pticks span {
      position: absolute;
      transform: translateX(-50%);
    }
    .plegend {
      display: flex;
      flex-wrap: wrap;
      gap: 6px 14px;
      font-size: 12px;
      color: var(--z-muted);
    }
    .plegend span {
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }
    .sw {
      width: 12px;
      height: 12px;
      border-radius: 3px;
      display: inline-block;
    }
    .sw.house {
      background: var(--z-charge);
    }
    .sw.faint {
      opacity: 0.35;
    }
    .sw.air {
      background: repeating-linear-gradient(
        45deg,
        var(--z-deliver) 0 2px,
        transparent 2px 4px
      );
      border: 1px solid var(--z-deliver);
      box-sizing: border-box;
    }
    h2 {
      margin: 0;
      font-family: var(--z-font-head);
      font-size: 20px;
    }
    h3 {
      margin: 8px 0 0;
      font-size: 14px;
    }
    .head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      margin-bottom: 8px;
    }
    .muted {
      margin: 0;
      font-size: 13px;
      color: var(--z-muted);
      line-height: 1.5;
    }
    .small {
      font-size: 12px;
    }
    .buttons {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }
    button {
      min-height: 44px;
      padding: 0 16px;
      border-radius: 10px;
      font: inherit;
      font-size: 14px;
      font-weight: 600;
      cursor: pointer;
    }
    button.small {
      min-height: 36px;
      padding: 0 12px;
      font-size: 13px;
    }
    .primary {
      border: 0;
      background: var(--z-text);
      color: var(--z-on-text);
    }
    .ghost {
      border: 1px solid var(--z-border);
      background: transparent;
      color: var(--z-text);
    }
    button:focus-visible {
      outline: 2px solid var(--z-charge);
      outline-offset: 2px;
    }
    :disabled {
      opacity: 0.6;
      cursor: not-allowed;
    }
    .note {
      margin: 0;
      padding: 10px 14px;
      border-radius: 10px;
      background: var(--z-info-bg);
      font-size: 13px;
      overflow-wrap: anywhere;
    }
    .note.error {
      color: var(--z-bad-text, #b3261e);
    }
    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
      font-variant-numeric: tabular-nums;
    }
    th,
    td {
      padding: 6px 4px;
      text-align: right;
      border-bottom: 1px solid var(--z-border);
    }
    thead th {
      color: var(--z-muted);
      font-weight: 500;
      font-size: 12px;
    }
    th:first-child {
      text-align: left;
    }
    td.bad {
      color: var(--z-bad-text, #b3261e);
      font-weight: 700;
    }
    .pbars {
      display: flex;
      align-items: flex-end;
      gap: 4px;
      height: 80px;
      margin: 6px 0;
    }
    .pb {
      flex: 1 1 0;
      height: 100%;
      display: flex;
      flex-direction: column;
      justify-content: flex-end;
      align-items: center;
      gap: 2px;
    }
    .pb i {
      width: 100%;
      max-width: 22px;
      border-radius: 3px 3px 0 0;
      background: var(--z-bar);
    }
    .pb i.today {
      background: var(--z-deliver);
    }
    .pb span {
      font-size: 10px;
      color: var(--z-muted);
    }
    button.info {
      width: 28px;
      min-width: 28px;
      padding: 0;
      border-radius: 50%;
      font-style: italic;
      font-weight: 700;
    }
    ul.appl {
      list-style: none;
      margin: 0;
      padding: 0;
    }
    ul.appl li {
      display: block;
      padding: 12px 0;
      border-top: 1px solid var(--z-border);
    }
    ul.appl li:first-child {
      border-top: 0;
    }
    .ahead {
      display: flex;
      gap: 10px;
      align-items: baseline;
      flex-wrap: wrap;
    }
    ul.appl p {
      margin: 2px 0 6px;
    }
    .chip.on {
      font-size: 11.5px;
      font-weight: 600;
      color: var(--z-charge);
      background: color-mix(in srgb, var(--z-charge) 12%, transparent);
      border-radius: 99px;
      padding: 1px 8px;
    }
    .aprof {
      width: 100%;
      max-width: 420px;
      height: 64px;
      display: block;
    }
    .aprof .area {
      fill: color-mix(in srgb, var(--z-charge) 18%, transparent);
    }
    .aprof .line {
      fill: none;
      stroke: var(--z-charge);
      stroke-width: 1.5;
      vector-effect: non-scaling-stroke;
    }
    .aaxis {
      display: flex;
      justify-content: space-between;
      max-width: 420px;
    }
    .gaps {
      list-style: none;
      margin: 0;
      padding: 0;
      display: flex;
      flex-direction: column;
      gap: 8px;
      font-size: 13px;
    }
    .gaps li {
      display: flex;
      flex-wrap: wrap;
      gap: 2px 12px;
      border-bottom: 1px solid var(--z-border);
      padding-bottom: 6px;
    }
    .gaps .when {
      font-variant-numeric: tabular-nums;
      font-weight: 600;
    }
    tr.total th,
    tr.total td {
      border-top: 2px solid var(--z-border);
      font-weight: 600;
    }
    .lasterror {
      text-align: left;
      color: var(--z-muted);
      font-size: 12px;
      overflow-wrap: anywhere;
    }
    ol {
      list-style: none;
      margin: 0;
      padding: 0;
    }
    li {
      display: grid;
      grid-template-columns: auto auto 1fr;
      gap: 4px 12px;
      align-items: baseline;
      padding: 10px 0;
      border-top: 1px solid var(--z-border);
      font-size: 14px;
      line-height: 1.45;
    }
    ul.exec {
      margin: 6px 0 0;
      padding: 0;
      list-style: none;
    }
    ul.exec > li {
      display: flex;
      flex-direction: column;
      gap: 2px;
      padding: 8px 0;
      font-size: 13px;
    }
    ul.exec .erow {
      color: var(--z-muted);
    }
    ul.exec .tag {
      display: inline-block;
      margin-left: 6px;
      padding: 0 6px;
      border-radius: 999px;
      background: var(--z-track);
      color: var(--z-muted);
      font-size: 11px;
    }
    time {
      color: var(--z-muted);
      font-variant-numeric: tabular-nums;
      font-size: 13px;
      white-space: nowrap;
    }
    .kind {
      font-size: 11px;
      padding: 1px 8px;
      border-radius: 999px;
      background: var(--z-info-bg);
      white-space: nowrap;
    }
    .k-warning {
      background: var(--z-warn-bg, var(--z-info-bg));
      color: var(--z-warn-text, var(--z-text));
    }
    .k-airco {
      background: var(--z-deliver-bg, var(--z-info-bg));
    }
    .skeleton {
      min-height: 120px;
      border-radius: 10px;
      background: var(--z-info-bg);
    }
    @media (max-width: 900px) {
      .g2 {
        grid-template-columns: minmax(0, 1fr);
      }
    }
    @media (max-width: 700px) {
      .card {
        padding: 16px;
      }
      li {
        grid-template-columns: auto 1fr;
      }
      li .text {
        grid-column: 1 / -1;
      }
    }
  `;
	}
};
R([T({ attribute: !1 })], Z.prototype, "view", void 0), R([T({ attribute: !1 })], Z.prototype, "uiLang", void 0), R([T()], Z.prototype, "locale", void 0), R([T()], Z.prototype, "timeZone", void 0), R([T({ attribute: !1 })], Z.prototype, "appliances", void 0), R([T({ attribute: !1 })], Z.prototype, "forecast", void 0), R([T({ attribute: !1 })], Z.prototype, "planForecast", void 0), R([E()], Z.prototype, "fqDay", void 0), R([E()], Z.prototype, "peakInfo", void 0), R([E()], Z.prototype, "runsOpen", void 0), R([E()], Z.prototype, "kindTip", void 0), R([E()], Z.prototype, "allGapsOpen", void 0), R([E()], Z.prototype, "allExecOpen", void 0), R([T({ type: Boolean })], Z.prototype, "admin", void 0), R([T({ attribute: !1 })], Z.prototype, "download", void 0), R([T({ attribute: !1 })], Z.prototype, "exportCosts", void 0), R([T({ attribute: !1 })], Z.prototype, "refresh", void 0), R([T({ attribute: !1 })], Z.prototype, "planCheck", void 0), R([T({ attribute: !1 })], Z.prototype, "selfUse", void 0), R([T({ attribute: !1 })], Z.prototype, "setNumbers", void 0), R([T({ attribute: !1 })], Z.prototype, "setNames", void 0), R([T({ attribute: !1 })], Z.prototype, "selfUseAct", void 0), R([T({ attribute: !1 })], Z.prototype, "smallPower", void 0), R([T({ attribute: !1 })], Z.prototype, "smallPowerAct", void 0), R([E()], Z.prototype, "spBusy", void 0), R([E()], Z.prototype, "spNow", void 0), R([E()], Z.prototype, "selfBusy", void 0), R([E()], Z.prototype, "selfError", void 0), R([E()], Z.prototype, "busy", void 0), R([E()], Z.prototype, "note", void 0), R([E()], Z.prototype, "dayKind", void 0), R([E()], Z.prototype, "metric", void 0), Z = R([r("zephyr-diagnostics")], Z);
// src/bill.ts
function La(e) {
	return e.fixed_month === null ? "no_fixed" : e.expected === null ? "early" : "full";
}
function Ra(e) {
	if (e.expected === null || e.expected <= 0) return null;
	let t = [
		Math.max(e.cost_so_far ?? 0, 0),
		Math.max(e.rest ?? 0, 0),
		Math.max(e.fixed_month ?? 0, 0) + Math.max(e.capacity_month ?? 0, 0)
	], n = t[0] + t[1] + t[2];
	return n <= 0 ? null : {
		soFar: t[0] / n,
		rest: t[1] / n,
		fixed: t[2] / n
	};
}
function za(e) {
	return e.advance_month === null || e.expected === null ? null : e.advance_month - e.expected;
}
function Ba(e) {
	return e.expected === null || e.expected_no_battery === null ? null : e.expected_no_battery - e.expected;
}
function Va(e) {
	return Math.round(e);
}
// src/savings.ts
var Ha, Ua = (e) => e <= 0 ? 0 : Math.ceil(e * 2) / 2;
function Wa(e, t = !1) {
	let n = e.map((e) => t ? Math.max(e.savings_solar ?? 0, 0) + Math.max(e.savings_battery ?? 0, 0) : e.savings_battery ?? 0), r = e.map((e) => t ? Math.min(e.savings_battery ?? 0, 0) : e.savings_battery ?? 0), i = [...n, ...r], a = i.map(Math.abs).filter((e) => e > 0).sort((e, t) => e - t), o = a.length ? a[Math.floor(a.length * .75)] : .5, s = Math.max(.5, o * 2), c = Math.min(s, Math.max(0, ...i)), l = Math.max(-s, Math.min(0, ...i));
	return {
		top: Math.max(.5, Ua(c)),
		bottom: -Ua(-l)
	};
}
var Q = class extends w {
	static {
		Ha = this;
	}
	constructor(...e) {
		super(...e), this.uiLang = "en", this.locale = "en", this.timeZone = "UTC", this.admin = !1, this.period = "today", this.form = Ha.storedForm(), this.busy = !1, this.result = null, this.batteryOnly = !1, this.billYear = !1;
	}
	tr(e, t = {}) {
		return F(this.uiLang, e, t);
	}
	render() {
		let e = this.view;
		if (!e) return b`<div class="skeleton"></div>`;
		let t = (this.period === "yesterday" ? e.periods.yesterday : e.periods[this.period]) ?? e.periods.today;
		return b`<div class="layout">
      ${e.bill ? this.renderBill(e.bill) : C}
      <section class="card hero" aria-labelledby="sv-title">
        <div class="head">
          <h2 id="sv-title">
            ${this.tr(t.includes_solar ? "savings.title_solar" : "savings.title")}
          </h2>
          <div
            class="tabs"
            role="group"
            aria-label=${this.tr("savings.period")}
          >
            ${[
			"yesterday",
			"today",
			"week",
			"month",
			"year"
		].map((t) => b`<button
                  type="button"
                  class=${t === this.period ? "on" : ""}
                  aria-pressed=${t === this.period ? "true" : "false"}
                  ?disabled=${t === "yesterday" && !e.periods.yesterday}
                  title=${t === "yesterday" && !e.periods.yesterday ? this.tr("savings.no_yesterday") : ""}
                  @click=${() => this.period = t}
                >
                  <span class="long">${this.tr(`savings.p_${t}`)}</span
                  ><span class="short">${this.tr(`savings.ps_${t}`)}</span>
                </button>`)}
          </div>
        </div>
        ${this.renderHero(t)}
      </section>
      <section class="card split" aria-labelledby="sv-split">
        <h2 id="sv-split">
          ${this.tr("savings.split_title", { period: this.tr(`savings.p_${this.period}`).toLowerCase() })}
        </h2>
        ${this.renderSplit(t)}
      </section>
      <section class="card days" aria-labelledby="sv-days">
        <h2 id="sv-days">${this.tr("savings.days_title")}</h2>
        ${this.renderDays(e.days)}
      </section>
      <section class="card notes" aria-labelledby="sv-notes">
        <h2 id="sv-notes">${this.tr("savings.notes_title")}</h2>
        <ul>
          <li>${this.tr("savings.note_compare")}</li>
          <li>${this.tr("savings.note_fixed")}</li>
          ${t.includes_solar ? b`<li>${this.tr("savings.note_solar")}</li>` : C}
          ${e.saldering_until ? b`<li>${this.tr("savings.note_saldering", { date: this.date(e.saldering_until) })}</li>` : C}
          ${e.backfilled_days && e.measured_since ? b`<li>
                  ${this.tr("savings.note_hourly", { date: this.date(e.measured_since) })}
                </li>` : C}
          ${e.since ? b`<li>${this.tr("savings.note_since", { date: this.date(e.since) })}</li>` : C}
        </ul>
      </section>
      ${this.admin && e.can_backfill ? this.renderBackfill(e) : C}
    </div>`;
	}
	approx(e) {
		return `≈ ${O(Va(e), this.locale).replace(/[,.]00(?=\D*$)/, "")}`;
	}
	openTariffs() {
		this.dispatchEvent(new CustomEvent("zephyr-open-settings", {
			detail: "tariffs",
			bubbles: !0,
			composed: !0
		}));
	}
	renderBill(e) {
		let t = new Intl.DateTimeFormat(this.locale, {
			month: "long",
			timeZone: "UTC"
		}).format(/* @__PURE__ */ new Date(`${e.month}-15T00:00:00Z`)), n = e.month.slice(0, 4);
		return b`<section class="card bill" aria-labelledby="sv-bill">
      <div class="head">
        <div>
          <h2 id="sv-bill">
            ${this.tr("bill.title", { period: this.billYear ? n : t })}
          </h2>
          <p class="muted">
            ${this.billYear ? this.tr("bill.sub_year", { date: e.year.since ? this.date(e.year.since) : "–" }) : this.tr("bill.sub_month")}
          </p>
        </div>
        <div class="tabs" role="group" aria-label=${this.tr("bill.period")}>
          ${[!1, !0].map((e) => b`<button
                type="button"
                class=${this.billYear === e ? "on" : ""}
                aria-pressed=${this.billYear === e ? "true" : "false"}
                @click=${() => this.billYear = e}
              >
                ${this.tr(e ? "bill.year" : "bill.month")}
              </button>`)}
        </div>
      </div>
      ${this.billYear ? this.renderBillYear(e) : this.renderBillMonth(e, t)}
    </section>`;
	}
	renderBillMonth(e, t) {
		let n = La(e), r = Ra(e), i = Ba(e), a = za(e), o = (e) => e === null ? "–" : O(e, this.locale), s = b`<div class="bleft">
      ${n === "no_fixed" ? b`<div class="bask" role="status">
              <p>${this.tr("bill.ask_fixed")}</p>
              ${this.admin ? b`<button
                      type="button"
                      class="ghost"
                      @click=${() => this.openTariffs()}
                    >
                      ${this.tr("bill.to_tariffs")}
                    </button>` : C}
            </div>` : b`<div class="bbig">
              ${n === "full" && e.expected !== null ? this.approx(e.expected) : "–"}
              <small
                >${n === "full" ? this.tr("bill.expected", { month: t }) : this.tr("bill.follows")}</small
              >
            </div>`}
      ${r ? b`<div class="bbar" aria-hidden="true">
                <i
                  class="sofar"
                  style=${`width:${(r.soFar * 100).toFixed(1)}%`}
                ></i
                ><i
                  class="rest"
                  style=${`width:${(r.rest * 100).toFixed(1)}%`}
                ></i
                ><i
                  class="fixed"
                  style=${`width:${(r.fixed * 100).toFixed(1)}%`}
                ></i>
              </div>
              <div class="blg">
                <span
                  ><b class="sofar"></b
                  >${this.tr("bill.leg_sofar", { v: o(e.cost_so_far) })}</span
                >
                <span
                  ><b class="rest"></b
                  >${this.tr("bill.leg_rest", { v: e.rest === null ? "–" : this.approx(e.rest) })}</span
                >
                <span
                  ><b class="fixed"></b
                  >${this.tr("bill.leg_fixed", { v: o(e.fixed_month) })}</span
                >
              </div>` : n === "no_fixed" ? b`<p class="bcmp">
                ${this.tr("bill.sofar_rest", {
			sofar: o(e.cost_so_far),
			rest: e.rest === null ? "–" : this.approx(e.rest)
		})}
              </p>` : C}
      ${n === "full" ? b`<p class="bcmp">
              ${e.expected_no_battery === null ? C : b`${this.tr("bill.without_battery")}
                      <b>${this.approx(e.expected_no_battery)}</b>`}${e.expected_no_solar === null ? C : b` · ${this.tr("bill.without_both")}
                      <b>${this.approx(e.expected_no_solar)}</b>`}
              ${i !== null && Math.abs(i) >= .5 ? b`<br />${this.tr(i >= 0 ? "bill.worth" : "bill.worth_neg")}
                      <span class=${i >= 0 ? "good" : ""}
                        >${this.approx(Math.abs(i))}</span
                      >.` : C}
            </p>` : C}
      ${e.advance_month === null ? b`<p class="bterm">
              ${this.tr("bill.ask_advance")}
              ${this.admin ? b`<button
                      type="button"
                      class="linkb"
                      @click=${() => this.openTariffs()}
                    >
                      ${this.tr("bill.to_tariffs")}
                    </button>` : C}
            </p>` : a === null ? b`<p class="bterm">
                ${this.tr("bill.advance_only", { advance: O(e.advance_month, this.locale) })}
              </p>` : b`<p class="bterm">
                ${this.tr(Math.round(a) >= 0 ? "bill.advance_lower" : "bill.advance_higher", {
			advance: O(e.advance_month, this.locale).replace(/[,.]00(?=\D*$)/, ""),
			diff: O(Math.abs(Va(a)), this.locale).replace(/[,.]00(?=\D*$)/, "")
		})}
              </p>`}
    </div>`, c = e.month + "-01", l = new Intl.DateTimeFormat(this.locale, {
			day: "numeric",
			month: "short",
			timeZone: "UTC"
		}), u = /* @__PURE__ */ new Date(`${c}T00:00:00Z`);
		return u.setUTCDate(Math.max(e.days_passed, 1)), b`<div class="bgrid">${s}${b`<div class="brows">
      <div class="br">
        <span
          >${this.tr("bill.row_sofar")}<small
            >${e.days_passed ? this.tr("bill.row_sofar_sub", {
			from: l.format(/* @__PURE__ */ new Date(`${c}T00:00:00Z`)),
			to: l.format(u)
		}) : this.tr("bill.row_sofar_today")}</small
          ></span
        ><b>${o(e.cost_so_far)}</b>
      </div>
      <div class="br">
        <span
          >${this.tr("bill.row_rest")}<small
            >${e.mean_day_cost === null ? this.tr("bill.row_rest_none") : this.tr("bill.row_rest_sub", {
			n: e.days_left,
			mean: O(e.mean_day_cost, this.locale),
			days: e.mean_days
		})}</small
          ></span
        ><b>${e.rest === null ? "–" : this.approx(e.rest)}</b>
      </div>
      <div class="br">
        <span
          >${this.tr("bill.row_fixed")}<small
            >${this.tr("bill.row_fixed_sub")}</small
          ></span
        >
        ${e.fixed_month === null ? b`<b class="missing">${this.tr("bill.not_filled")}</b>` : b`<b>${o(e.fixed_month)}</b>`}
      </div>
      ${e.capacity_month == null ? C : b`<div class="br">
              <span
                >${this.tr("bill.row_capacity")}<small
                  >${this.tr("bill.row_capacity_sub", { kw: D(e.capacity_avg_kw ?? 2.5, this.locale, 2) })}</small
                ></span
              ><b>${o(e.capacity_month)}</b>
            </div>`}
      <div class="br tot">
        <span>${this.tr("bill.expected_cap", { month: t })}</span>
        <b>${e.expected === null ? "–" : this.approx(e.expected)}</b>
      </div>
      <div class="br">
        <span
          >${this.tr("bill.row_kwh")}<small
            >${this.tr("bill.row_kwh_sub")}</small
          ></span
        >
        <b class="plain"
          >${e.import_kwh === null ? "–" : `${D(e.import_kwh, this.locale, 0)} kWh`}
          /
          ${e.export_kwh === null ? "–" : `${D(e.export_kwh, this.locale, 0)} kWh`}</b
        >
      </div>
    </div>`}</div>`;
	}
	renderBillYear(e) {
		let t = e.year, n = (e) => e === null ? "–" : O(e, this.locale);
		return b`<div class="bgrid">
      <div class="bleft">
        ${t.total === null ? b`<div class="bask" role="status">
                <p>${this.tr("bill.ask_fixed")}</p>
                ${this.admin ? b`<button
                        type="button"
                        class="ghost"
                        @click=${() => this.openTariffs()}
                      >
                        ${this.tr("bill.to_tariffs")}
                      </button>` : C}
              </div>` : b`<div class="bbig">
                  ${((e) => O(Math.round(e), this.locale).replace(/[,.]00(?=\D*$)/, ""))(t.total)}<small>${this.tr("bill.year_incl")}</small>
                </div>
                <p class="bcmp">
                  ${t.total_no_battery === null ? C : b`${this.tr("bill.without_battery")}
                          <b>${this.approx(t.total_no_battery)}</b>`}${t.total_no_solar === null ? C : b` · ${this.tr("bill.without_both")}
                          <b>${this.approx(t.total_no_solar)}</b>`}
                </p>`}
        <p class="muted small">${this.tr("bill.no_year_expect")}</p>
      </div>
      <div class="brows">
        <div class="br">
          <span>${this.tr("bill.row_energy")}</span><b>${n(t.cost)}</b>
        </div>
        <div class="br">
          <span
            >${this.tr("bill.row_fixed")}<small
              >${this.tr("bill.row_fixed_year")}</small
            ></span
          ><b>${n(t.fixed)}</b>
        </div>
        <div class="br tot">
          <span>${this.tr("bill.total")}</span><b>${n(t.total)}</b>
        </div>
      </div>
    </div>`;
	}
	choices(e, t = "sensor") {
		return _i(this.states, t, e);
	}
	picker(e, t, n, r, i) {
		let a = `bf-${e}`, o = r ? n.find((e) => e.id === r) ?? {
			id: r,
			name: r
		} : null;
		return b`<label class="field" for=${a}>
      <span
        >${t}${i ? b` <em>(${this.tr("savings.optional")})</em>` : C}</span
      >
      <input
        id=${a}
        type="text"
        list=${`${a}-list`}
        autocomplete="off"
        placeholder=${this.tr("savings.choose_entity")}
        .value=${o ? yi(o) : ""}
        @change=${(t) => {
			let r = t.target.value;
			this.form = {
				...this.form,
				[e]: vi(r, n) ?? (r.trim() ? r.trim() : null)
			};
		}}
      />
      <datalist id=${`${a}-list`}>
        ${n.map((e) => b`<option value=${yi(e)}></option>`)}
      </datalist>
    </label>`;
	}
	defaultFirst(e) {
		let t = e.measured_since ?? (/* @__PURE__ */ new Date()).toISOString().slice(0, 10), n = /* @__PURE__ */ new Date(`${t}T12:00:00Z`);
		return n.setUTCDate(n.getUTCDate() - 30), n.toISOString().slice(0, 10);
	}
	static storedForm() {
		try {
			let e = window.localStorage.getItem("zephyr.backfill"), t = e ? JSON.parse(e) : {};
			return {
				charge_entity: t.charge_entity,
				discharge_entity: t.discharge_entity,
				price_entity: t.price_entity,
				soc_entity: t.soc_entity
			};
		} catch {
			return {};
		}
	}
	async run(e) {
		if (this.backfill && !this.busy) {
			if (e) try {
				window.localStorage.setItem("zephyr.backfill", JSON.stringify(e));
			} catch {}
			this.busy = !0, this.result = null;
			try {
				this.result = await this.backfill(e);
			} catch (e) {
				this.result = {
					ok: !1,
					error: e?.message ?? String(e)
				};
			} finally {
				this.busy = !1;
			}
		}
	}
	renderBackfill(e) {
		let t = this.choices("energy"), n = {
			first: this.form.first ?? this.defaultFirst(e),
			charge_entity: this.form.charge_entity ?? "",
			discharge_entity: this.form.discharge_entity ?? "",
			solar_entity: this.form.solar_entity === void 0 ? e.defaults?.solar_entity ?? null : this.form.solar_entity,
			price_entity: this.form.price_entity === void 0 ? e.defaults?.price_entity ?? null : this.form.price_entity,
			soc_entity: this.form.soc_entity ?? null
		}, r = !!(n.first && n.charge_entity && n.discharge_entity), i = this.result;
		return b`<section class="card backfill" aria-labelledby="sv-bf">
      <h2 id="sv-bf">${this.tr("savings.bf_title")}</h2>
      <p class="muted">
        ${this.tr("savings.bf_intro", { date: e.measured_since ? this.date(e.measured_since) : "–" })}
      </p>
      <div class="form">
        <label class="field" for="bf-first">
          <span>${this.tr("savings.bf_first")}</span>
          <input
            id="bf-first"
            type="date"
            .value=${n.first}
            max=${e.measured_since ?? ""}
            @change=${(e) => this.form = {
			...this.form,
			first: e.target.value
		}}
          />
        </label>
        ${this.picker("charge_entity", this.tr("savings.bf_charge"), t, n.charge_entity, !1)}
        ${this.picker("discharge_entity", this.tr("savings.bf_discharge"), t, n.discharge_entity, !1)}
        ${this.picker("solar_entity", this.tr("savings.bf_solar"), t, n.solar_entity, !0)}
        ${this.picker("soc_entity", this.tr("savings.bf_soc"), this.choices("battery"), n.soc_entity, !0)}
        <fieldset class="field price">
          <legend>${this.tr("savings.bf_price")}</legend>
          <label class="radio">
            <input
              type="radio"
              name="bf-price"
              .checked=${n.price_entity === "energyzero"}
              @change=${() => this.form = {
			...this.form,
			price_entity: "energyzero"
		}}
            />
            ${this.tr("savings.bf_price_ez")}
          </label>
          <label class="radio">
            <input
              type="radio"
              name="bf-price"
              .checked=${n.price_entity !== "energyzero"}
              @change=${() => this.form = {
			...this.form,
			price_entity: e.defaults?.price_entity === "energyzero" ? null : e.defaults?.price_entity ?? null
		}}
            />
            ${this.tr("savings.bf_price_sensor")}
          </label>
          ${n.price_entity === "energyzero" ? C : this.picker("price_entity", this.tr("savings.bf_price_pick"), this.choices(null), n.price_entity, !1)}
        </fieldset>
      </div>
      <p class="muted small">${this.tr("savings.bf_help")}</p>
      <div class="buttons">
        <button
          type="button"
          class="primary"
          ?disabled=${!r || this.busy}
          @click=${() => void this.run(n)}
        >
          ${this.tr(this.busy ? "savings.bf_busy" : "savings.bf_run")}
        </button>
        ${e.backfilled_days ? b`<button
                type="button"
                class="ghost"
                ?disabled=${this.busy}
                @click=${() => void this.run(null)}
              >
                ${this.tr("savings.bf_clear", { n: e.backfilled_days })}
              </button>` : C}
      </div>
      ${i ? b`<p class=${i.ok ? "result" : "result bad"} role="status">
              ${i.ok ? i.removed === void 0 ? i.days ? this.tr("savings.bf_done", {
			n: i.days,
			first: this.date(i.first),
			last: this.date(i.last),
			skipped: i.skipped ?? 0,
			unpriced: (i.hours ?? 0) - (i.priced_hours ?? 0)
		}) + (i.price_failed_days ? ` ${this.tr("savings.bf_ez_failed", { n: i.price_failed_days })}` : "") + (i.warnings?.includes("pv_in_battery_counters") ? ` ${this.tr("savings.bf_warn_pv")}` : "") : this.tr("savings.bf_nothing") : this.tr("savings.bf_removed", { n: i.removed }) : this.tr(`savings.bf_err_${i.error}`, { entities: (i.entities ?? []).join(", ") })}
            </p>` : C}
    </section>`;
	}
	date(e) {
		return new Intl.DateTimeFormat(this.locale, {
			day: "numeric",
			month: "long",
			year: "numeric",
			timeZone: this.timeZone
		}).format(new Date(e));
	}
	renderHero(e) {
		if (e.cost === null || e.cost_no_battery === null || e.savings_battery === null) return b`<p class="muted">${this.tr("savings.no_data")}</p>`;
		let t = e.includes_solar && e.savings_total != null && e.cost_no_solar != null, n = t ? e.savings_total : e.savings_battery, r = n < 0, i = Math.max(e.cost, e.cost_no_battery, t ? e.cost_no_solar : 0, .01);
		return b`<div class="big ${r ? "loss" : "win"}">
        <span class="amount"
          >${r ? "−" : ""}${O(Math.abs(n), this.locale)}</span
        >
        <span class="label"
          >${this.tr(r ? "savings.lost" : "savings.saved")}</span
        >
      </div>
      <div class="compare">
        ${t ? b`<div class="row">
                <span class="name">${this.tr("savings.without_both")}</span>
                <span class="bar"
                  ><i
                    class="ns"
                    style="width:${Math.max(0, e.cost_no_solar) / i * 100}%"
                  ></i
                ></span>
                <span class="val"
                  >${O(e.cost_no_solar, this.locale)}</span
                >
              </div>` : C}
        <div class="row">
          <span class="name">${this.tr("savings.without")}</span>
          <span class="bar"
            ><i
              class="nb"
              style="width:${Math.max(0, e.cost_no_battery) / i * 100}%"
            ></i
          ></span>
          <span class="val">${O(e.cost_no_battery, this.locale)}</span>
        </div>
        <div class="row">
          <span class="name">${this.tr(`savings.cost_${this.period}`)}</span>
          <span class="bar"
            ><i
              class="paid"
              style="width:${Math.max(0, e.cost) / i * 100}%"
            ></i
          ></span>
          <span class="val">${O(e.cost, this.locale)}</span>
        </div>
      </div>
      ${e.incomplete_quarters ? b`<p class="warn">
              ${this.tr("savings.incomplete", {
			n: e.incomplete_quarters,
			total: e.quarters
		})}
            </p>` : e.short ? b`<p class="warn">
                ${this.tr("savings.yesterday_short", { n: e.quarters })}
              </p>` : C}
      ${e.includes_solar && e.solar_quarters_missing ? b`<p class="info">
              ${this.tr("savings.solar_partial", {
			n: e.quarters - e.solar_quarters_missing,
			total: e.quarters
		})}
            </p>` : C}`;
	}
	renderDays(e) {
		if (!e.length) return b`<p class="muted">${this.tr("savings.no_data")}</p>`;
		let t = !this.batteryOnly && e.some((e) => e.savings_solar != null), { top: n, bottom: r } = Wa(e, t), i = n - r, a = n / i * 100, o = (e) => new Intl.DateTimeFormat(this.locale, {
			weekday: "short",
			day: "numeric",
			month: "short",
			timeZone: "UTC"
		}).format(/* @__PURE__ */ new Date(`${e}T12:00:00Z`)), s = e.reduce((e, n) => e + (n.savings_battery ?? 0) + (t ? n.savings_solar ?? 0 : 0), 0);
		return b`${e.some((e) => e.savings_solar != null) ? b`<label class="only">
          <input
            type="checkbox"
            .checked=${this.batteryOnly}
            @change=${(e) => this.batteryOnly = e.target.checked}
          />
          ${this.tr("savings.battery_only")}
        </label>` : C}
      <p class="muted">
        ${this.tr("savings.days_total", {
			n: e.length,
			amount: O(s, this.locale)
		})}
      </p>
      <div class="dchart">
        <div class="daxis" aria-hidden="true">
          <span style="top:0">${O(n, this.locale)}</span>
          <span style="top:${a}%">€ 0</span>
          ${r < 0 ? b`<span style="top:100%">−${O(-r, this.locale)}</span>` : C}
        </div>
        <div class="dbars">
          <div class="zero" style="top:${a}%"></div>
          ${e.map((e) => {
			let s = e.savings_battery ?? 0, c = t ? Math.max(e.savings_solar ?? 0, 0) : 0, l = s + c, u = Math.max(r, Math.min(n, l)), d = u !== l, f = Math.abs(u) / i * 100, p = l >= 0 ? `top:${a - f}%;height:${f}%` : `top:${a}%;height:${f}%`, m = [
				t && e.savings_solar != null ? this.tr("savings.day_split", {
					sun: O(e.savings_solar, this.locale),
					bat: O(s, this.locale)
				}) : "",
				e.estimated ? this.tr("savings.day_estimated") : "",
				e.incomplete ? this.tr("savings.day_incomplete") : "",
				e.hourly ? this.tr("savings.day_hourly") : ""
			].filter(Boolean), h = `${o(e.day)}: ${e.savings_battery === null ? this.tr("savings.unknown") : O(l, this.locale)}${m.length ? ` (${m.join(", ")})` : ""}`, g = t && c > 0 ? Math.min(c, n) / i * 100 : 0, ee = s >= 0 ? Math.min(s, Math.max(n - c, 0)) : Math.max(s, r), te = Math.abs(ee) / i * 100, _ = s >= 0 ? `top:${a - g - te}%;height:${te}%` : `top:${a}%;height:${te}%`, ne = `${e.incomplete ? " part" : ""}${e.hourly || e.estimated ? " hourly" : ""}`;
			return b`<div class="dcol" title=${h} aria-label=${h}>
              ${t ? b`${g > 0 ? b`<i class=${`sun${ne}`} style="top:${a - g}%;height:${g}%"></i>` : C}
                      <i
                        class=${`${s >= 0 ? "win" : "loss"}${ne}${d ? " cut" : ""}`}
                        style=${_}
                      ></i>` : b`<i
                      class=${`${l >= 0 ? "win" : "loss"}${ne}${d ? " cut" : ""}`}
                      style=${p}
                    ></i>`}
              ${d ? b`<span class=${l >= 0 ? "cutlabel up" : "cutlabel down"}>${l >= 0 ? "▲" : "▼"} ${O(l, this.locale)}</span>` : C}
            </div>`;
		})}
        </div>
        <div class="dticks" aria-hidden="true">
          ${e.map((t, n) => n % 7 == 0 && e.length - n > 3 ? b`<span style="left:${(n + .5) / e.length * 100}%"
                  >${new Intl.DateTimeFormat(this.locale, {
			day: "numeric",
			month: "short",
			timeZone: "UTC"
		}).format(/* @__PURE__ */ new Date(`${t.day}T12:00:00Z`))}</span
                >` : C)}
        </div>
      </div>
      <div class="legend">
        ${t ? b`<span><i class="sw sun"></i>${this.tr("savings.leg_sun")}</span>` : C}
        <span><i class="sw win"></i>${this.tr("savings.leg_win")}</span>
        <span><i class="sw loss"></i>${this.tr("savings.leg_loss")}</span>
        <span><i class="sw part"></i>${this.tr("savings.leg_part")}</span>
        ${e.some((e) => e.hourly) ? b`<span><i class="sw hourly"></i>${this.tr("savings.leg_hourly")}</span>` : C}
        ${e.some((e) => e.estimated) ? b`<span><i class="sw hourly"></i>${this.tr("savings.leg_estimated")}</span>` : C}
      </div>`;
	}
	renderSplit(e) {
		let t = e.savings_solar_via_battery, n = e.savings_trade, r = e.discharge_kwh > 0 && e.savings_battery !== null ? e.savings_battery / e.discharge_kwh : null, i = e.includes_solar && e.savings_solar != null;
		return b`${i ? b`<dl class="group">
                <div class="grouphead">
                  <dt><i class="sw sun"></i>${this.tr("savings.sun_group")}</dt>
                  <dd>${O(e.savings_solar, this.locale)}</dd>
                </div>
                <div>
                  <dt>${this.tr("savings.sun_direct")}</dt>
                  <dd>${O(e.solar_direct_value ?? 0, this.locale)}</dd>
                  <p>
                    ${A(e.solar_direct_kwh ?? 0, this.locale)} ·
                    ${this.tr("savings.sun_direct_help")}
                  </p>
                </div>
                <div>
                  <dt>${this.tr("savings.sun_export")}</dt>
                  <dd>${O(e.solar_export_value ?? 0, this.locale)}</dd>
                  <p>
                    ${this.tr("savings.sun_export_help")}${e.solar_bonus_value ? ` ${this.tr("savings.sun_bonus", { euro: O(e.solar_bonus_value, this.locale) })}` : ""}${this.view?.saldering_until && /* @__PURE__ */ new Date() >= new Date(this.view.saldering_until) ? ` ${this.tr("savings.sun_after_saldering")}` : ""}
                  </p>
                </div>
              </dl>
              <dl class="group">
                <div class="grouphead">
                  <dt>
                    <i class="sw win"></i>${this.tr("savings.battery_group")}
                  </dt>
                  <dd>
                    ${e.savings_battery === null ? "–" : O(e.savings_battery, this.locale)}
                  </dd>
                </div>
              </dl>` : C}
      <dl>
        <div>
          <dt><i class="sw solar"></i>${this.tr("savings.solar_part")}</dt>
          <dd>${t === null ? "–" : O(t, this.locale)}</dd>
          <p>${this.tr("savings.solar_part_help")}</p>
        </div>
        <div>
          <dt><i class="sw trade"></i>${this.tr("savings.trade_part")}</dt>
          <dd>${n === null ? "–" : O(n, this.locale)}</dd>
          <p>${this.tr("savings.trade_part_help")}</p>
        </div>
      </dl>
      <div class="facts">
        <span
          ><b>${A(e.charge_kwh, this.locale)}</b>
          ${this.tr("savings.charged")}</span
        >
        <span
          ><b>${A(e.discharge_kwh, this.locale)}</b>
          ${this.tr("savings.delivered")}</span
        >
        ${r === null ? C : b`<span><b>${O(r, this.locale)}</b> ${this.tr("savings.per_kwh")}</span>`}
        ${i && e.solar_kwh != null ? b`<span><b>${A(e.solar_kwh, this.locale)}</b> ${this.tr("savings.sun_total")}</span>` : C}
        ${i && e.self_consumption != null ? b`<span><b>${Math.round(e.self_consumption * 100)} %</b> ${this.tr("savings.self_consumption")}</span>` : C}
      </div>`;
	}
	static {
		this.styles = u`
    :host {
      display: block;
      color: var(--z-text);
      font-family: var(--z-font);
    }
    .layout {
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
      gap: 16px;
    }
    .card {
      background: var(--z-card);
      border: 1px solid var(--z-border);
      border-radius: 16px;
      padding: 20px 24px;
      min-width: 0;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    h2 {
      margin: 0;
      font-family: var(--z-font-head);
      font-size: 20px;
    }
    .head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
    }
    .tabs {
      display: inline-flex;
      padding: 3px;
      border-radius: 999px;
      background: var(--z-track);
    }
    .tabs button {
      min-height: 32px;
      padding: 0 12px;
      border: 0;
      border-radius: 999px;
      background: transparent;
      color: var(--z-text);
      font: inherit;
      font-size: 13px;
      cursor: pointer;
    }
    .tabs button:disabled {
      opacity: 0.4;
      cursor: default;
    }
    .tabs button.on {
      background: var(--z-text);
      color: var(--z-on-text);
      font-weight: 600;
    }
    .muted {
      margin: 0;
      color: var(--z-muted);
      font-size: 13px;
    }
    .big {
      display: flex;
      align-items: baseline;
      gap: 10px;
    }
    .amount {
      font-family: var(--z-font-head);
      font-size: 44px;
      font-weight: 700;
      font-variant-numeric: tabular-nums;
    }
    .big.win .amount {
      color: var(--z-export);
    }
    .big.loss .amount {
      color: var(--z-deliver);
    }
    .label {
      color: var(--z-muted);
      font-size: 15px;
    }
    .compare {
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    .row {
      display: grid;
      grid-template-columns: 110px 1fr auto;
      align-items: center;
      gap: 10px;
      font-size: 14px;
    }
    .bar {
      height: 12px;
      border-radius: 6px;
      background: var(--z-track);
      overflow: hidden;
    }
    .bar i {
      display: block;
      height: 100%;
      border-radius: 6px;
    }
    .bar .nb {
      background: var(--z-hold-a);
    }
    .bar .ns {
      background: var(--z-solar);
    }
    .info {
      margin: 0;
      padding: 8px 12px;
      border-radius: 10px;
      background: var(--z-track);
      color: var(--z-muted);
      font-size: 13px;
    }
    i.sun,
    .sw.sun {
      background: var(--z-solar);
    }
    .only {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      font-size: 13px;
      color: var(--z-muted);
      align-self: flex-end;
    }
    .subhead {
      margin: 4px 0 0;
      display: flex;
      align-items: center;
      gap: 6px;
      font-size: 14px;
      justify-content: space-between;
    }
    .subhead span {
      font-variant-numeric: tabular-nums;
    }
    .grouphead dt,
    .grouphead dd {
      font-size: 15px;
    }
    .bar .paid {
      background: var(--z-text);
    }
    .val {
      font-weight: 600;
      font-variant-numeric: tabular-nums;
    }
    .warn {
      margin: 0;
      padding: 8px 12px;
      border-radius: 10px;
      background: var(--z-warn-bg);
      color: var(--z-warn-text);
      font-size: 13px;
    }
    .bill {
      grid-column: 1 / -1;
    }
    .bill .head {
      align-items: flex-start;
    }
    .bill h2 + .muted {
      margin-top: 4px;
    }
    .bgrid {
      display: grid;
      grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr);
      gap: 28px;
      margin-top: 14px;
      align-items: start;
    }
    .bleft {
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .bleft p {
      margin: 0;
    }
    .bbig {
      font-family: var(--z-font-head);
      font-size: 40px;
      font-weight: 700;
      line-height: 1.1;
    }
    .bbig small {
      margin-left: 8px;
      color: var(--z-muted);
      font-family: inherit;
      font-size: 15px;
      font-weight: 400;
    }
    .bbar {
      display: flex;
      height: 12px;
      overflow: hidden;
      border-radius: 6px;
      background: var(--z-track);
    }
    .bbar i {
      display: block;
      height: 100%;
    }
    .sofar {
      background: var(--z-charge);
    }
    .rest {
      background: var(--z-charge);
      opacity: 0.35;
    }
    .fixed {
      background: var(--z-hold-a);
    }
    .blg {
      display: flex;
      flex-wrap: wrap;
      gap: 6px 14px;
      color: var(--z-muted);
      font-size: 12px;
    }
    .blg b {
      display: inline-block;
      width: 9px;
      height: 9px;
      margin-right: 5px;
      border-radius: 2px;
      vertical-align: -1px;
    }
    .bcmp {
      color: var(--z-muted);
      font-size: 13px;
      line-height: 1.6;
    }
    .bcmp b {
      color: var(--z-text);
    }
    .bcmp .good {
      color: var(--z-export);
      font-weight: 600;
      white-space: nowrap;
    }
    .bterm {
      padding: 10px 12px;
      border: 1px dashed var(--z-border);
      border-radius: 10px;
      color: var(--z-muted);
      font-size: 13px;
    }
    .bask {
      display: flex;
      flex-direction: column;
      align-items: flex-start;
      gap: 8px;
      padding: 12px 14px;
      border: 1px solid var(--z-warn-text);
      border-radius: 10px;
      font-size: 13px;
    }
    .linkb {
      padding: 0;
      border: 0;
      background: none;
      color: inherit;
      font: inherit;
      text-decoration: underline;
      cursor: pointer;
    }
    .brows {
      font-size: 14px;
    }
    .br {
      display: flex;
      justify-content: space-between;
      gap: 12px;
      padding: 6px 0;
      border-bottom: 1px solid var(--z-border);
    }
    .br:last-child {
      border-bottom: 0;
    }
    .br small {
      display: block;
      color: var(--z-muted);
      font-size: 12px;
    }
    .br b {
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
    }
    .br b.plain {
      font-weight: 500;
    }
    .br b.missing {
      color: var(--z-warn-text);
    }
    .br.tot {
      margin-top: 4px;
      padding-top: 9px;
      border-top: 1px solid var(--z-border);
      font-weight: 700;
    }
    .days,
    .notes {
      grid-column: 1 / -1;
    }
    .dchart {
      position: relative;
      height: 200px;
      margin: 6px 0 26px 56px;
    }
    .daxis span {
      position: absolute;
      left: -56px;
      width: 50px;
      transform: translateY(-50%);
      text-align: right;
      font-size: 11px;
      color: var(--z-muted);
    }
    .dbars {
      position: absolute;
      inset: 0;
      display: flex;
      gap: 3px;
    }
    .zero {
      position: absolute;
      left: 0;
      right: 0;
      border-top: 1px solid var(--z-border);
    }
    .dcol {
      position: relative;
      flex: 1 1 0;
    }
    .dcol i {
      position: absolute;
      left: 0;
      right: 0;
      border-radius: 2px;
    }
    i.win,
    .sw.win {
      background: var(--z-export);
    }
    i.loss,
    .sw.loss {
      background: var(--z-deliver);
    }
    i.part {
      opacity: 0.45;
    }
    i.loss.cut {
      border-bottom: 3px dashed var(--z-card);
    }
    i.win.cut {
      border-top: 3px dashed var(--z-card);
    }
    .cutlabel {
      position: absolute;
      left: 50%;
      transform: translateX(-50%);
      white-space: nowrap;
      font-size: 11px;
      font-weight: 700;
      color: var(--z-text);
      background: var(--z-card);
      padding: 0 4px;
      border-radius: 4px;
    }
    .cutlabel.down {
      top: calc(100% + 2px);
    }
    .cutlabel.up {
      bottom: calc(100% + 2px);
    }
    .dcol:last-child .cutlabel {
      left: auto;
      right: 0;
      transform: none;
    }
    .short {
      display: none;
    }
    i.hourly {
      background-image: repeating-linear-gradient(
        135deg,
        rgba(255, 255, 255, 0.45) 0 2px,
        transparent 2px 5px
      );
    }
    .sw.hourly {
      background: var(--z-export)
        repeating-linear-gradient(
          135deg,
          rgba(255, 255, 255, 0.55) 0 2px,
          transparent 2px 4px
        );
    }
    .backfill {
      grid-column: 1 / -1;
    }
    .form {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 12px 16px;
    }
    .field {
      display: flex;
      flex-direction: column;
      gap: 4px;
      font-size: 13px;
      font-weight: 600;
    }
    .field em {
      font-weight: 400;
      color: var(--z-muted);
    }
    fieldset.field {
      margin: 0;
      padding: 0;
      border: 0;
      min-width: 0;
    }
    fieldset.field legend {
      padding: 0;
      margin-bottom: 4px;
    }
    .radio {
      display: flex;
      align-items: center;
      gap: 8px;
      min-height: 32px;
      font-weight: 400;
    }
    .radio input {
      min-height: 0;
      width: 18px;
      height: 18px;
      margin: 0;
    }
    .field input {
      min-height: 40px;
      padding: 0 10px;
      border: 1px solid var(--z-border);
      border-radius: 10px;
      background: var(--z-bg);
      color: var(--z-text);
      font: inherit;
      font-weight: 400;
    }
    .small {
      font-size: 12px;
    }
    .buttons {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }
    .buttons button {
      min-height: 44px;
      padding: 0 16px;
      border-radius: 10px;
      font: inherit;
      font-size: 14px;
      font-weight: 600;
      cursor: pointer;
    }
    .primary {
      border: 0;
      background: var(--z-text);
      color: var(--z-on-text);
    }
    .ghost {
      border: 1px solid var(--z-border);
      background: transparent;
      color: var(--z-text);
    }
    button:disabled {
      opacity: 0.5;
      cursor: not-allowed;
    }
    .result {
      margin: 0;
      padding: 10px 14px;
      border-radius: 10px;
      background: var(--z-good-bg);
      color: var(--z-good-text);
      font-size: 13px;
    }
    .result.bad {
      background: var(--z-bad-bg);
      color: var(--z-bad-text);
    }
    .sw.part {
      background: repeating-linear-gradient(
        45deg,
        var(--z-export) 0 2px,
        transparent 2px 4px
      );
      border: 1px solid var(--z-export);
      box-sizing: border-box;
    }
    .dticks {
      position: absolute;
      left: 0;
      right: 0;
      bottom: -20px;
      font-size: 11px;
      color: var(--z-muted);
    }
    .dticks span {
      position: absolute;
      transform: translateX(-50%);
      white-space: nowrap;
    }
    .legend {
      display: flex;
      flex-wrap: wrap;
      gap: 6px 14px;
      font-size: 12px;
      color: var(--z-muted);
    }
    .legend span,
    dt {
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }
    .sw {
      width: 12px;
      height: 12px;
      border-radius: 3px;
      display: inline-block;
      flex: none;
    }
    .sw.solar {
      background: var(--z-solar);
    }
    .sw.trade {
      background: var(--z-charge);
    }
    dl {
      margin: 0;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    dl div {
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 2px 12px;
    }
    dt {
      font-weight: 600;
      font-size: 14px;
    }
    dd {
      margin: 0;
      font-weight: 700;
      font-variant-numeric: tabular-nums;
    }
    dl p {
      grid-column: 1 / -1;
      margin: 0;
      font-size: 13px;
      color: var(--z-muted);
      line-height: 1.45;
    }
    .facts {
      display: flex;
      flex-wrap: wrap;
      gap: 6px 16px;
      padding-top: 10px;
      border-top: 1px solid var(--z-border);
      font-size: 13px;
      color: var(--z-muted);
    }
    .facts b {
      color: var(--z-text);
    }
    .notes ul {
      margin: 0;
      padding-left: 18px;
      font-size: 13px;
      color: var(--z-muted);
      line-height: 1.5;
      display: flex;
      flex-direction: column;
      gap: 4px;
    }
    .skeleton {
      height: 320px;
      border-radius: 16px;
      background: var(--z-track);
    }
    @media (max-width: 900px) {
      .layout {
        grid-template-columns: 1fr;
      }
      .bgrid {
        grid-template-columns: 1fr;
        gap: 16px;
      }
      .bbig {
        font-size: 32px;
      }

      .card {
        padding: 16px;
      }
      .amount {
        font-size: 36px;
      }
      .long {
        display: none;
      }
      .short {
        display: inline;
      }
      .row {
        grid-template-columns: 90px 1fr auto;
      }
    }
  `;
	}
};
R([T({ attribute: !1 })], Q.prototype, "view", void 0), R([T({ attribute: !1 })], Q.prototype, "uiLang", void 0), R([T()], Q.prototype, "locale", void 0), R([T()], Q.prototype, "timeZone", void 0), R([T({ type: Boolean })], Q.prototype, "admin", void 0), R([T({ attribute: !1 })], Q.prototype, "states", void 0), R([T({ attribute: !1 })], Q.prototype, "backfill", void 0), R([E()], Q.prototype, "period", void 0), R([E()], Q.prototype, "form", void 0), R([E()], Q.prototype, "busy", void 0), R([E()], Q.prototype, "result", void 0), R([E()], Q.prototype, "batteryOnly", void 0), R([E()], Q.prototype, "billYear", void 0), Q = Ha = R([r("zephyr-savings")], Q);
// src/zephyr-panel.ts
var Ga = "/zephyr_static", Ka = [
	[
		"Inter",
		400,
		"inter-latin-400-normal.woff2"
	],
	[
		"Inter",
		600,
		"inter-latin-600-normal.woff2"
	],
	[
		"Inter",
		700,
		"inter-latin-700-normal.woff2"
	],
	[
		"Space Grotesk",
		700,
		"space-grotesk-latin-700-normal.woff2"
	]
];
function qa(e) {
	let t = "zephyr-fonts";
	if (document.getElementById(t)) return;
	let n = document.createElement("style");
	n.id = t, n.textContent = Ka.map(([t, n, r]) => `@font-face{font-family:"${t}";font-style:normal;font-weight:${n};font-display:swap;src:url("${e}/fonts/${r}") format("woff2");}`).join("\n"), document.head.appendChild(n);
}
var Ja = ["testing"], $ = class extends w {
	constructor(...e) {
		super(...e), this.narrow = !1, this.status = "loading", this.view = "plan", this.clockMs = Date.now(), this.batteryDaysAt = 0, this.period = Kt(), this.openGroup = null, this.appliancesFor = null, this.confirmLive = !1, this.confirmUpdate = !1, this.controlBusy = !1, this.controlError = null, this.pendingMode = null, this.planFor = "", this.planBusy = !1, this.subscribing = !1, this.reloadSince = null, this.onReady = () => {
			this.status = "loading", this.subscribe();
		}, this.onDisconnected = () => {
			this.unsubscribe = void 0, this.status = "disconnected";
		}, this.planAppliance = async (e, t) => {
			if (this.hass) try {
				this.appliancesView = await this.hass.callWS({
					type: "zephyr/appliances/plan",
					appliance: e,
					...t
				});
			} catch (e) {
				this.controlError = e?.message ?? String(e);
			}
		}, this.clearAppliance = async (e) => {
			if (this.hass) try {
				this.appliancesView = await this.hass.callWS({
					type: "zephyr/appliances/clear",
					appliance: e
				});
			} catch (e) {
				this.controlError = e?.message ?? String(e);
			}
		}, this.saveSets = async (e) => {
			this.hass && await this.hass.callWS({
				type: "zephyr/sets/update",
				sets: e
			});
		}, this.setOffgrid = async (e, t) => {
			this.hass && (await this.hass.callWS({
				type: "zephyr/sets/offgrid",
				set_id: e,
				mode: t
			}), await this.refreshSets());
		}, this.namesLoading = !1, this.backfillSavings = async (e) => {
			if (!this.hass) return {
				ok: !1,
				error: "no_connection"
			};
			let t = await this.hass.callWS(e ? {
				type: "zephyr/savings/backfill",
				...e
			} : {
				type: "zephyr/savings/backfill",
				clear: !0
			});
			return t.ok && await this.loadSavings(), t;
		}, this.settingsAsked = !1, this.smallPowerAct = async (e) => {
			this.hass && (this.smallPower = Pa(await this.hass.callWS({ type: `zephyr/measure_small_power/${e.kind}` })), this.smallPower?.running && await this.loadSmallPower());
		}, this.selfUseAct = async (e) => {
			if (this.hass) {
				if (e.kind === "standby") {
					let e = this.now?.entities.mode;
					if (!e) return;
					await this.hass.callWS({
						type: "call_service",
						domain: "select",
						service: "select_option",
						service_data: {
							entity_id: e,
							option: "standby"
						}
					});
				} else if (e.kind === "start") {
					this.selfUse = await this.hass.callWS({
						type: "zephyr/self_use/start",
						minutes: e.minutes
					});
					return;
				} else {
					this.selfUse = await this.hass.callWS({ type: "zephyr/self_use/stop" });
					return;
				}
				await new Promise((e) => window.setTimeout(e, 1500)), await this.loadSelfUse();
			}
		}, this.downloadDiagnostics = async () => {
			if (!this.hass || !this.eventsView) return;
			let e = await this.hass.callWS({
				type: "auth/sign_path",
				path: `/api/diagnostics/config_entry/${this.eventsView.entry_id}`
			}), t = document.createElement("a");
			t.href = e.path, t.download = "", document.body.appendChild(t), t.click(), t.remove();
		}, this.exportCosts = async () => {
			if (!this.hass) throw Error("no connection");
			let e = await this.hass.callWS({ type: "zephyr/costs/csv" }), t = URL.createObjectURL(new Blob([e.csv], { type: "text/csv;charset=utf-8" })), n = document.createElement("a");
			return n.href = t, n.download = e.filename, document.body.appendChild(n), n.click(), n.remove(), window.setTimeout(() => URL.revokeObjectURL(t), 1e4), {
				path: e.filename,
				rows: e.rows
			};
		}, this.saveAppliances = async (e) => {
			if (this.hass) try {
				await this.hass.callWS({
					type: "zephyr/appliances/update",
					appliances: e
				}), this.appliancesFor = null;
			} catch (e) {
				this.controlError = e?.message ?? String(e);
			}
		}, this.removeAppliance = async (e) => {
			if (this.hass) try {
				await this.hass.callWS({
					type: "zephyr/appliances/remove",
					appliance_id: e
				}), this.appliancesFor = null;
			} catch (e) {
				this.controlError = e?.message ?? String(e);
			}
		}, this.signPath = async (e) => {
			if (!this.hass) throw Error("no hass");
			return (await this.hass.callWS({
				type: "auth/sign_path",
				path: e,
				expires: 86400
			})).path;
		}, this.houseCall = async (e) => {
			if (!this.hass) throw Error("no hass");
			return this.hass.callWS(e);
		}, this.saveHouse = async (e, t) => {
			if (this.hass) {
				try {
					await this.hass.callWS({
						type: "zephyr/house/layout",
						floors: e,
						hidden: t
					});
				} catch (e) {
					this.controlError = e?.message ?? String(e);
				}
				await this.loadSettings();
			}
		}, this.setVacation = async (e, t) => {
			let n = this.settingsView?.vacation?.entities;
			if (this.hass && n?.switch) {
				this.controlError = null;
				try {
					e && t && n.until && await this.hass.callWS({
						type: "call_service",
						domain: "datetime",
						service: "set_value",
						service_data: {
							entity_id: n.until,
							datetime: `${t.replace("T", " ")}:00`
						}
					}), await this.hass.callWS({
						type: "call_service",
						domain: "switch",
						service: e ? "turn_on" : "turn_off",
						service_data: { entity_id: n.switch }
					});
				} catch (e) {
					this.controlError = e?.message ?? String(e);
				}
				await this.loadSettings();
			}
		}, this.saveSettings = async (e, t) => {
			if (!this.hass) return {
				ok: !1,
				errors: { base: "failed" }
			};
			let n = await this.hass.callWS({
				type: "zephyr/settings/set",
				changes: e,
				reset: t
			});
			return n.ok && (n.reload ? (window.setTimeout(() => void this.loadSettings(), 3e3), window.setTimeout(() => void this.loadSettings(), 8e3)) : this.loadSettings()), n;
		};
	}
	get base() {
		return this.panel?.config?.static ?? Ga;
	}
	get uiLang() {
		return it(this.hass?.locale?.language ?? this.hass?.language);
	}
	get locale() {
		return this.hass?.locale?.language ?? this.hass?.language ?? "en";
	}
	get timeZone() {
		return this.hass?.config.time_zone ?? Intl.DateTimeFormat().resolvedOptions().timeZone;
	}
	tr(e, t = {}) {
		return F(this.uiLang, e, t);
	}
	connectedCallback() {
		super.connectedCallback(), qa(this.base), this.clockTimer = window.setInterval(() => this.clockMs = Date.now(), 3e4), this.planTimer = window.setInterval(() => void this.loadPlan(!0), 3e5), this.hass && this.subscribe();
	}
	disconnectedCallback() {
		super.disconnectedCallback(), window.clearInterval(this.clockTimer), window.clearInterval(this.planTimer), window.clearInterval(this.setsTimer), window.clearTimeout(this.retryTimer), this.watch(void 0), this.stop();
	}
	updated(e) {
		e.has("hass") && this.hass && (this.toggleAttribute("dark", !!this.hass.themes?.darkMode), this.hass.connection !== this.watchedConnection && this.watch(this.hass.connection), !this.unsubscribe && !this.subscribing && this.status !== "disconnected" && this.subscribe());
	}
	watch(e) {
		this.watchedConnection?.removeEventListener("ready", this.onReady), this.watchedConnection?.removeEventListener("disconnected", this.onDisconnected), this.watchedConnection = e, e?.addEventListener("ready", this.onReady), e?.addEventListener("disconnected", this.onDisconnected);
	}
	async subscribe() {
		if (!(!this.hass || this.subscribing || this.unsubscribe)) {
			this.subscribing = !0, window.clearTimeout(this.retryTimer);
			try {
				this.unsubscribe = await this.hass.connection.subscribeMessage((e) => this.onEvent(e), { type: "zephyr/subscribe" });
			} catch (t) {
				t.code === "not_loaded" ? this.link({
					type: "not_loaded",
					at: Date.now()
				}) : this.retry(e);
			} finally {
				this.subscribing = !1;
			}
		}
	}
	async stop() {
		let e = this.unsubscribe;
		this.unsubscribe = void 0;
		try {
			await e?.();
		} catch {}
	}
	async loadBatteryDays() {
		if (!(!this.hass || Date.now() - this.batteryDaysAt < 9e5)) {
			this.batteryDaysAt = Date.now();
			try {
				this.batteryDays = await this.hass.callWS({ type: "zephyr/battery_days" }), this.batteryDaysAt = Date.now();
			} catch {}
		}
	}
	async loadPlan(e = !1) {
		let t = this.now;
		if (!this.hass || !t?.price_entity || this.planBusy) {
			t && !t.price_entity && (this.planView = void 0);
			return;
		}
		let n = t.plan?.calculated_at ?? "none";
		if (e || n !== this.planFor) {
			this.planBusy = !0;
			try {
				this.planView = await this.hass.callWS({ type: "zephyr/plan" }), this.planFor = n;
			} catch {} finally {
				this.planBusy = !1;
			}
		}
	}
	async loadAppliances() {
		let e = this.now?.appliances_revision;
		if (this.hass && e != null && e !== this.appliancesFor) {
			this.appliancesFor = e;
			try {
				this.appliancesView = await this.hass.callWS({ type: "zephyr/appliances" });
			} catch {
				this.appliancesFor = null;
			}
		}
	}
	runInputs() {
		let e = this.appliancesView;
		if (!e) return [];
		let t = new Map(e.appliances.map((e) => [e.id, e]));
		return e.planned.flatMap((e) => {
			let n = e.fixed_start ?? e.best_start, r = t.get(e.appliance);
			return n && r ? [{
				name: r.name,
				start: n,
				minutes: e.minutes ?? r.minutes,
				fixed: e.fixed_start !== null
			}] : [];
		});
	}
	entityPlatforms() {
		let e = this.hass?.entities;
		if (!e) return {};
		let t = {};
		for (let [n, r] of Object.entries(e)) r.platform && n.startsWith("sensor.") && (t[n] = r.platform);
		return t;
	}
	async loadSetNames() {
		if (!(!this.hass || this.setsView || this.namesLoading)) {
			this.namesLoading = !0;
			try {
				this.setsView = await this.hass.callWS({ type: "zephyr/sets" });
			} catch {} finally {
				this.namesLoading = !1;
			}
		}
	}
	async refreshSets() {
		if (this.hass) try {
			this.setsView = await this.hass.callWS({ type: "zephyr/sets" });
		} catch {}
	}
	async loadSets() {
		if (this.hass && this.view === "sets") try {
			this.setsView = await this.hass.callWS({ type: "zephyr/sets" }), this.batteryDays = await this.hass.callWS({ type: "zephyr/battery_days" });
		} catch {}
	}
	async loadStroom() {
		if (this.hass && this.view === "stroom") try {
			this.stroomView = await this.hass.callWS({ type: "zephyr/stroom" });
		} catch {}
	}
	async loadSavings() {
		if (this.hass && this.view === "savings") try {
			this.savingsView = await this.hass.callWS({ type: "zephyr/savings" });
		} catch {}
	}
	async loadSettings() {
		if (this.hass) try {
			let e = await this.hass.callWS({ type: "zephyr/settings/get" });
			this.settingsView = {
				...e,
				groups: e.groups.filter((e) => !Ja.includes(e.key))
			};
		} catch {}
	}
	async loadEvents() {
		if (this.hass && this.view === "diagnostics") {
			try {
				this.eventsView = await this.hass.callWS({ type: "zephyr/events" }), this.planCheck = await this.hass.callWS({
					type: "zephyr/plan_check",
					days: 14
				});
			} catch {}
			await this.loadSelfUse(), await this.loadSmallPower();
			try {
				this.forecastQuality = await this.hass.callWS({ type: "zephyr/price_forecast" });
			} catch {
				this.forecastQuality = void 0;
			}
		}
	}
	async loadSmallPower() {
		if (this.hass) {
			try {
				this.smallPower = Pa(await this.hass.callWS({ type: "zephyr/small_power" }));
			} catch {
				this.smallPower = void 0;
			}
			window.clearTimeout(this.smallPowerTimer), this.smallPower?.running && this.isConnected && (this.smallPowerTimer = window.setTimeout(() => void this.loadSmallPower(), 3e3));
		}
	}
	async loadSelfUse() {
		if (this.hass) try {
			this.selfUse = await this.hass.callWS({ type: "zephyr/self_use" });
			let e = Object.keys(this.selfUse.last?.sets ?? {}).length > 1;
			this.selfUse.shadow && e && !this.setsView && (this.setsView = await this.hass.callWS({ type: "zephyr/sets" }));
		} catch {
			this.selfUse = void 0;
		}
	}
	get admin() {
		return !!this.hass?.user?.is_admin;
	}
	async callService(e, t, n) {
		if (this.hass && !this.controlBusy) {
			this.controlBusy = !0, this.controlError = null;
			try {
				await this.hass.callWS({
					type: "call_service",
					domain: e,
					service: t,
					service_data: n
				});
			} catch (e) {
				this.controlError = e?.message ?? String(e);
			} finally {
				this.controlBusy = !1;
			}
		}
	}
	setMode(e) {
		let t = this.now?.entities.mode;
		t && e !== this.now?.mode && (this.pendingMode = e, window.clearTimeout(this.pendingTimer), this.pendingTimer = window.setTimeout(() => this.pendingMode = null, 5e3), this.callService("select", "select_option", {
			entity_id: t,
			option: e
		}));
	}
	async setLive(e) {
		let t = this.now?.entities.live;
		this.confirmLive = !1, t && await this.callService("switch", e ? "turn_on" : "turn_off", { entity_id: t });
	}
	refreshView() {
		this.view === "sets" ? this.loadSets() : this.view === "settings" ? (this.loadSettings(), this.refreshSets()) : this.view === "savings" ? this.loadSavings() : this.view === "stroom" ? this.loadStroom() : this.view === "diagnostics" ? this.loadEvents() : this.view === "plan" && !this.settingsView && this.loadSettings();
	}
	show(e) {
		this.view = e, window.clearInterval(this.setsTimer), e === "sets" ? (this.loadSets(), this.setsTimer = window.setInterval(() => void this.loadSets(), 1e4)) : e === "settings" ? (this.loadSettings(), this.refreshSets()) : e === "plan" && !this.settingsView ? this.loadSettings() : e === "savings" ? this.loadSavings() : e === "stroom" ? (this.loadStroom(), this.setsTimer = window.setInterval(() => void this.loadStroom(), 5e3)) : e === "diagnostics" && (this.loadEvents(), this.setsTimer = window.setInterval(() => void this.loadEvents(), 15e3));
	}
	link(e) {
		let t = n({
			status: this.status,
			since: this.reloadSince
		}, e);
		return this.status = t.state.status, this.reloadSince = t.state.since, t.retryMs !== void 0 && this.retry(t.retryMs), !!t.refresh;
	}
	retry(e) {
		window.clearTimeout(this.retryTimer), this.retryTimer = window.setTimeout(() => void this.subscribe(), e);
	}
	onEvent(e) {
		if (e.type === "now") {
			this.now = e.data, this.pendingMode === e.data.mode && (this.pendingMode = null);
			let t = this.link({ type: "now" });
			this.clockMs = Date.now(), this.loadPlan(), this.loadAppliances(), this.loadBatteryDays(), e.data.sets_total > 1 && this.loadSetNames(), this.view === "plan" && !this.settingsView && !this.settingsAsked && (this.settingsAsked = !0, this.loadSettings()), t && this.refreshView();
		} else e.type === "unloaded" && (this.unsubscribe = void 0, this.link({
			type: "unloaded",
			at: Date.now()
		}));
	}
	render() {
		return b`
      <div class="page">
        ${this.renderHeader()}
        <main>${this.renderBanner()} ${this.renderView()}</main>
      </div>
    `;
	}
	renderHeader() {
		let e = this.now, t = [
			["plan", "menu.plan"],
			["stroom", "menu.stroom"],
			["sets", (e?.sets_total ?? 1) <= 1 ? "menu.battery" : "menu.sets"],
			["savings", "menu.savings"],
			["settings", "menu.settings"],
			["diagnostics", "menu.diagnostics"]
		];
		return b`
      <header>
        <div class="brand">
          <img src="${this.base}/logo.png" alt="" width="32" height="32" />
          <span>ZEPHYR</span>
        </div>
        <nav aria-label=${this.tr("menu.label")}>
          ${t.map(([e, t]) => b`<button
                type="button"
                class=${this.view === e ? "tab active" : "tab"}
                aria-current=${this.view === e ? "page" : "false"}
                @click=${() => this.show(e)}
              >
                ${this.tr(t)}
              </button>`)}
        </nav>
        <div class="meta">
          ${e ? this.renderControls(e) : C} ${this.renderVersion()}
        </div>
      </header>
    `;
	}
	renderControls(e) {
		let t = this.admin && !!e.entities?.mode, n = this.admin && !!e.entities?.live, r = this.tr(e.live ? "header.live" : "header.shadow"), i = this.tr(e.live ? "header.live_title" : "header.shadow_title");
		return b`${t ? b`<label class="chipselect">
            <span class="sr">${this.tr("control.mode")}</span>
            <select
              class="chip"
              ?disabled=${this.controlBusy}
              @change=${(e) => this.setMode(e.target.value)}
            >
              ${e.modes.map((t) => b`<option value=${t} ?selected=${t === e.mode}>${this.tr(`mode.${t}`)}</option>`)}
            </select>
          </label>` : b`<span class="chip">${this.tr(`mode.${e.mode}`)}</span>`}
    ${n ? b`<span class="livewrap">
            <button
              type="button"
              class=${e.live ? "chip live" : "chip"}
              title=${i}
              aria-pressed=${e.live ? "true" : "false"}
              aria-expanded=${this.confirmLive ? "true" : "false"}
              ?disabled=${this.controlBusy}
              @click=${() => e.live ? void this.setLive(!1) : this.confirmLive = !this.confirmLive}
            >
              ${r}
            </button>
            ${this.confirmLive && !e.live ? this.renderConfirmLive(e) : C}
          </span>` : b`<span class=${e.live ? "chip live" : "chip"} title=${i}
            >${r}</span
          >`}`;
	}
	renderVersion() {
		let e = this.panel?.config?.version;
		if (!e) return C;
		let t = Hn(e, Bn(this.hass?.states));
		return t.kind === "version" ? b`<span class="version">v${t.running}</span>` : t.kind === "restart" ? this.admin ? b`<span class="livewrap verwrap">
            <button
              type="button"
              class="chip warn"
              aria-expanded=${this.confirmUpdate ? "true" : "false"}
              @click=${() => this.confirmUpdate = !this.confirmUpdate}
            >
              ${this.tr("version.restart")}
            </button>
            ${this.confirmUpdate ? this.renderConfirm(this.tr("version.restart_title"), this.tr("version.restart_text", {
			running: t.running,
			installed: t.installed
		}), this.tr("version.restart_do"), () => this.callService("homeassistant", "restart", {})) : C}
          </span>` : b`<span class="version"
            >${this.tr("version.restart_other", { running: t.running })}</span
          >` : this.admin ? b`<span class="livewrap verwrap">
      <button
        type="button"
        class="chip update"
        aria-expanded=${this.confirmUpdate ? "true" : "false"}
        ?disabled=${t.busy}
        @click=${() => this.confirmUpdate = !this.confirmUpdate}
      >
        ${t.busy ? this.tr("version.busy") : this.tr("version.update", { latest: t.latest })}
      </button>
      ${this.confirmUpdate && !t.busy ? this.renderConfirm(this.tr("version.update_title", { latest: t.latest }), this.tr("version.update_text", { running: t.running }), this.tr("version.update_do"), () => this.callService("update", "install", { entity_id: t.entity }), t.url) : C}
    </span>` : b`<span class="version"
        >${this.tr("version.update_other", {
			running: t.running,
			latest: t.latest
		})}</span
      >`;
	}
	renderConfirm(e, t, n, r, i = null) {
		return b`<div class="popover" role="dialog" aria-label=${e}>
      <strong>${e}</strong>
      <p>${t}</p>
      ${i ? b`<p>
              <a href=${i} target="_blank" rel="noreferrer"
                >${this.tr("version.notes")}</a
              >
            </p>` : C}
      <div class="row">
        <button
          type="button"
          class="ghost"
          @click=${() => this.confirmUpdate = !1}
        >
          ${this.tr("control.cancel")}
        </button>
        <button
          type="button"
          class="primary"
          ?disabled=${this.controlBusy}
          @click=${async () => {
			await r(), this.confirmUpdate = !1;
		}}
        >
          ${n}
        </button>
      </div>
    </div>`;
	}
	renderConfirmLive(e) {
		let t = e.blockers.length > 0;
		return b`<div
      class="popover"
      role="dialog"
      aria-label=${this.tr("control.live_title")}
    >
      <strong>${this.tr("control.live_title")}</strong>
      <p>${this.tr(t ? "control.live_blocked" : "control.live_text")}</p>
      ${t ? b`<ul>
              ${e.blockers.map((e) => b`<li>${sa(e, this.uiLang, Xt(this.setsView))}</li>`)}
            </ul>` : C}
      <div class="row">
        <button
          type="button"
          class="ghost"
          @click=${() => this.confirmLive = !1}
        >
          ${this.tr("control.cancel")}
        </button>
        <button
          type="button"
          class="primary"
          ?disabled=${t || this.controlBusy}
          @click=${() => void this.setLive(!0)}
        >
          ${this.tr("control.live_start")}
        </button>
      </div>
    </div>`;
	}
	renderBanner() {
		if (this.controlError && this.status === "ok") return b`<div class="banner" role="alert">
        ${this.tr("control.failed", { error: this.controlError })}
        <button
          type="button"
          class="link"
          @click=${() => this.controlError = null}
        >
          ${this.tr("control.close")}
        </button>
      </div>`;
		switch (this.status) {
			case "not_loaded": return b`<div class="banner" role="status">
          ${this.tr("status.not_loaded")}
        </div>`;
			case "reloading": return b`<div class="banner info" role="status">
          ${this.tr("status.reloading")}
        </div>`;
			case "disconnected": return b`<div class="banner" role="status">
          ${this.tr("status.disconnected", { time: this.now ? M(this.now.updated_at, this.locale, this.timeZone) : "–" })}
        </div>`;
			default: return C;
		}
	}
	renderView() {
		return this.view === "plan" ? this.renderPlan() : this.view === "sets" ? b`<zephyr-sets
        class=${this.status === "ok" ? "" : "stale"}
        .view=${this.setsView}
        .fuseGroups=${this.now?.fuse_groups ?? null}
        .days=${this.batteryDays}
        .uiLang=${this.uiLang}
        .locale=${this.locale}
        .timeZone=${this.timeZone}
        ?admin=${this.admin}
        .save=${this.saveSets}
        .setOffgrid=${this.setOffgrid}
        .reload=${() => this.refreshSets()}
      ></zephyr-sets>` : this.view === "settings" ? b`<zephyr-settings
        class=${this.status === "ok" ? "" : "stale"}
        ?reloading=${this.status === "reloading"}
        .view=${this.settingsView}
        .sets=${this.setsView}
        .loadPriceSources=${this.hass ? () => this.hass.callWS({ type: "zephyr/price_sources" }) : void 0}
        .saveSets=${this.saveSets}
        .reloadSets=${() => this.refreshSets()}
        .uiLang=${this.uiLang}
        .locale=${this.locale}
        .friendlyName=${(e) => this.hass?.states?.[e]?.attributes?.friendly_name}
        .states=${this.hass?.states}
        .platforms=${this.entityPlatforms()}
        .save=${this.saveSettings}
        .setVacation=${this.setVacation}
        .saveHouse=${this.saveHouse}
        .houseCall=${this.houseCall}
        .sign=${this.signPath}
        .base=${this.base}
        .reload=${() => this.loadSettings()}
        .openGroup=${this.openGroup}
        .appliances=${this.appliancesView}
        .saveAppliances=${this.saveAppliances}
        .removeAppliance=${this.removeAppliance}
      ></zephyr-settings>` : this.view === "stroom" ? b`<zephyr-stroom
        class=${this.status === "ok" ? "" : "stale"}
        .now=${this.now}
        .view=${this.stroomView}
        .base=${this.base}
        .sign=${this.signPath}
        .states=${this.hass?.states}
        .uiLang=${this.uiLang}
        .locale=${this.locale}
        .timeZone=${this.timeZone}
      ></zephyr-stroom>` : this.view === "savings" ? b`<zephyr-savings
        class=${this.status === "ok" ? "" : "stale"}
        .view=${this.savingsView}
        .uiLang=${this.uiLang}
        .locale=${this.locale}
        .timeZone=${this.timeZone}
        ?admin=${this.admin}
        .states=${this.hass?.states}
        .backfill=${this.backfillSavings}
        @zephyr-open-settings=${(e) => {
			this.openGroup = e.detail, this.show("settings");
		}}
      ></zephyr-savings>` : this.view === "diagnostics" ? b`<zephyr-diagnostics
        class=${this.status === "ok" ? "" : "stale"}
        .view=${this.eventsView}
        .uiLang=${this.uiLang}
        .locale=${this.locale}
        .timeZone=${this.timeZone}
        ?admin=${this.admin}
        .download=${this.downloadDiagnostics}
        .exportCosts=${this.exportCosts}
        .refresh=${() => void this.loadEvents()}
        .planCheck=${this.planCheck}
        .planForecast=${this.planView?.price_forecast}
        .appliances=${this.appliancesView}
        .selfUse=${Da(this.selfUse, this.now?.live) ? this.selfUse : void 0}
        .setNumbers=${Object.fromEntries((this.setsView?.sets ?? []).map((e) => [e.id, e.number]))}
        .setNames=${Xt(this.setsView)}
        .selfUseAct=${this.selfUseAct}
        .smallPower=${this.smallPower}
        .forecast=${this.forecastQuality}
        .smallPowerAct=${this.smallPowerAct}
      ></zephyr-diagnostics>` : this.renderComing();
	}
	renderComing() {
		return b`<section class="card coming">
      ${this.tr("status.coming")}
    </section>`;
	}
	renderPlan() {
		let e = this.now;
		if (!e) return this.status === "not_loaded" ? b`` : b`<section class="cards" aria-busy="true">
        ${[
			0,
			1,
			2
		].map(() => b`<div class="card skeleton" aria-hidden="true"></div>`)}
      </section>`;
		let t = this.status === "ok" ? "" : "stale", n = Wi(this.settingsView);
		return b`${n ? b`<div class="banner" role="alert">
              ${n.to ? this.tr("settings.src_replaced", {
			from: n.from ?? "",
			to: n.to
		}) : this.tr("settings.src_replaced_none", { from: n.from ?? "" })}
              <button
                type="button"
                class="link"
                @click=${() => this.show("settings")}
              >
                ${this.tr("settings.src_choose_other")}
              </button>
            </div>` : C}
      <section class="cards ${t}" aria-label=${this.tr("now.title")}>
        ${this.renderNow(e)} ${this.renderBattery(e)}
        ${this.renderNext(e)}
      </section>
      ${e.price_entity ? this.renderPlanParts(e, t) : C}`;
	}
	renderPlanParts(e, t) {
		let n = null;
		return e.mode === "dynamic_forecasting" ? e.live || (n = this.tr("plan.shadow_note")) : n = this.tr("plan.mode_note", { mode: this.tr(`mode.${e.mode}`) }), b`${n ? b`<div class="banner info" role="note">${n}</div>` : C}
      <zephyr-prices-plan
        class=${t}
        .view=${this.planView}
        .uiLang=${this.uiLang}
        .locale=${this.locale}
        .timeZone=${this.timeZone}
        ?narrow=${this.narrow}
        .period=${this.period}
        .runs=${this.runInputs()}
        @zephyr-period=${(e) => this.period = e.detail}
        @zephyr-open-settings=${(e) => {
			this.openGroup = e.detail, this.show("settings");
		}}
        ><zephyr-appliances
          .view=${this.appliancesView}
          .quarters=${this.planView?.quarters ?? []}
          .uiLang=${this.uiLang}
          .locale=${this.locale}
          .timeZone=${this.timeZone}
          .clockMs=${this.clockMs}
          .plan=${this.planAppliance}
          .clear=${this.clearAppliance}
        ></zephyr-appliances
      ></zephyr-prices-plan>
      ${this.planView ? b`<section class="duo ${t}">${this.renderBlocks(this.planView)} ${this.renderWhy(this.planView)}</section>` : C}`;
	}
	range(e) {
		let t = M(e.start, this.locale, this.timeZone), n = M(e.end, this.locale, this.timeZone), r = `${this.tr("blocks.tomorrow")} `, i = P(e.start, this.clockMs, this.timeZone), a = P(new Date(e.end).getTime() - 1, this.clockMs, this.timeZone);
		return `${i ? "" : r}${t}–${i && !a ? r : ""}${n}`;
	}
	shownBlocks(e) {
		let t = _t(e.quarters, this.timeZone)[1] ?? null;
		return kt(e.blocks, this.period, new Date(this.clockMs).toISOString(), t, this.timeZone);
	}
	renderBlocks(e) {
		let t = this.shownBlocks(e).slice(0, 12);
		return b`<article class="card">
      <h2>${this.tr(`blocks.title_${this.period}`)}</h2>
      ${t.length ? b`<ul class="blocks">
              ${t.map((e) => b`<li>
                    <span class="when">${this.range(e)}</span>
                    <span
                      class="swatch"
                      style="background:${L(e.action)}"
                    ></span>
                    <span class="what"
                      >${this.tr(`blocks.what_${e.action}`)}${e.indicative ? b` <em>(${this.tr("blocks.indicative")})</em>` : C}</span
                    >
                    <span class="detail"
                      >${this.tr(`blocks.${e.action}`, {
			kwh: A(e.kwh, this.locale),
			price: O(e.price, this.locale)
		})}${(e.solar_kwh ?? 0) >= .1 ? b`<span class="sun"
                              >${this.tr("blocks.solar", { kwh: A(e.solar_kwh ?? 0, this.locale) })}</span
                            >` : C}</span
                    >
                  </li>`)}
            </ul>` : b`<p class="text">
              ${this.tr(this.period === "tomorrow" ? "blocks.none_tomorrow" : "blocks.none")}
            </p>`}
    </article>`;
	}
	when(e) {
		let t = M(e, this.locale, this.timeZone);
		return P(e, this.clockMs, this.timeZone) ? t : `${this.tr("blocks.tomorrow")} ${t}`;
	}
	whyText(e, t) {
		let n = e.why, r = (e) => O(e ?? 0, this.locale), i = (e) => j(e ?? 0, this.locale).replace(" ", "\xA0"), a = [], o = () => {
			n.limit === "full" ? a.push(this.tr("why.b.limit_full", {
				time: this.when(e.end),
				soc: i(n.soc_end)
			})) : n.limit === "solar" ? a.push(this.tr("why.b.limit_solar", { kwh: A(n.solar_kwh_later ?? 0, this.locale, 1) })) : n.limit === "enough" && n.soc_end !== void 0 && a.push(this.tr("why.b.limit_enough", { soc: i(n.soc_end) }));
		};
		switch (n.code) {
			case "charge_grid": {
				a.push(this.tr("why.b.cost", { cost: r(n.cost_in_battery) })), n.value_later !== void 0 && a.push(this.tr(n.gain !== void 0 && n.gain >= .05 ? "why.b.later_gain" : "why.b.later", {
					later: r(n.value_later),
					gain: r(n.gain)
				})), o();
				let i = t.find((t) => t.code === "earlier_dearer" && t.before === e.start);
				i && i.code === "earlier_dearer" && a.push(this.tr("why.b.earlier_dearer", {
					time: this.when(i.before),
					price: r(i.price)
				}));
				break;
			}
			case "charge_solar":
				a.push(this.tr("why.b.charge_solar")), o();
				break;
			case "hold_for_later":
				a.push(this.tr(n.peak ? "why.b.hold_for_later_peak" : "why.b.hold_for_later", {
					from: this.when(n.later_from ?? e.end),
					later: r(n.value_later),
					peak: r(n.peak?.price),
					at: n.peak ? this.when(n.peak.start) : ""
				}));
				break;
			case "hold_wait_cheaper":
				a.push(this.tr("why.b.hold_wait_cheaper", {
					time: this.when(n.wait_for?.start ?? e.end),
					price: r(n.wait_for?.price)
				}));
				break;
			case "hold_empty": {
				let e = t.find((e) => e.code === "buffer");
				a.push(e && e.code === "buffer" ? this.tr("why.b.buffer", {
					buffer: i(e.buffer_pct),
					min: i(e.min_soc)
				}) : this.tr("why.b.hold_empty"));
				break;
			}
			case "deliver":
				a.push(this.tr(n.cost_in_battery === void 0 ? "why.b.deliver_start" : "why.b.deliver", {
					later: r(n.value_later),
					cost: r(n.cost_in_battery)
				}));
				break;
			case "export":
				a.push(this.tr(n.value_later === void 0 ? "why.b.export_plain" : "why.b.export", {
					price: r(e.price),
					later: r(n.value_later)
				}));
				break;
			case "hold_export":
				a.push(this.tr("why.b.hold_export", { price: r(n.value_later) }));
				break;
			case "deliver_room_solar":
			case "export_room_solar":
				a.push(this.tr("why.b.room_solar", {
					time: this.when(n.full_at ?? n.solar_from ?? e.end),
					kwh: A(n.surplus_kwh ?? n.room_kwh ?? 0, this.locale, 1),
					price: r(n.sell_then)
				})), n.code === "export_room_solar" && a.push(this.tr("why.b.room_export_solar", {
					now: r(n.sell_now ?? e.price),
					then: r(n.sell_then)
				})), n.code === "export_room_solar" && (n.gain ?? 0) >= .05 && a.push(this.tr("why.b.room_gain", { gain: r(n.gain) }));
				break;
			case "deliver_room_negative":
			case "export_room_negative":
				a.push(this.tr(n.code === "deliver_room_negative" ? "why.b.room_negative" : "why.b.room_negative_short", {
					from: this.when(n.neg_from ?? e.end),
					to: M(n.neg_to ?? e.end, this.locale, this.timeZone),
					price: r(n.buy_min),
					kwh: A(n.room_kwh ?? 0, this.locale, 1)
				})), n.code === "export_room_negative" && (n.gain ?? 0) >= .05 && a.push(this.tr("why.b.room_gain", { gain: r(n.gain) }));
				break;
			default: a.push(this.tr(`why.b.${n.code}`));
		}
		return a.join(" ");
	}
	renderWhyBlocks(e) {
		let t = this.shownBlocks(e).filter((e) => e.why);
		if (!t.length) return null;
		let n = e.why_notes ?? [], r = vt(e.quarters, this.period, this.timeZone), i = (e) => new Intl.DateTimeFormat("en-CA", { timeZone: this.timeZone }).format(new Date(e)), a = new Set(r.map((e) => i(e.start))), o = i(new Date(this.clockMs).toISOString()), s = t.map((e) => {
			let t = e.why.code === "hold_empty", r = t ? this.tr("why.b.empty_from", { time: this.when(e.start) }) : `${this.tr(`blocks.what_${e.action === "hold_export" ? "hold" : e.action}`)} ${this.range(e)}`, i = t || e.action === "hold_export" ? "" : ` · ${e.action === "deliver" ? this.tr("why.b.avg", { price: O(e.price, this.locale) }) : O(e.price, this.locale)}`;
			return b`<li class="wb">
        <span
          class="wbar"
          style="background:${t ? "var(--z-empty)" : L(e.action)}"
        ></span>
        <div>
          <b>${r}</b><span class="muted">${i}</span><br />
          <span class="muted">${this.whyText(e, n)}</span>
        </div>
      </li>`;
		});
		for (let e of n) {
			if (e.code !== "solar_day" || !a.has(e.day) || e.kwh < .05) continue;
			let t = (e) => A(e, this.locale, 1), n = [
				e.to_battery_kwh >= .05 ? this.tr("why.b.sun_to_battery", { kwh: t(e.to_battery_kwh) }) : null,
				e.to_house_kwh >= .05 ? this.tr("why.b.sun_to_house", { kwh: t(e.to_house_kwh) }) : null,
				e.to_grid_kwh >= .05 ? this.tr("why.b.sun_to_grid", { kwh: t(e.to_grid_kwh) }) : null
			].filter((e) => e !== null), r = e.to_battery_kwh < .05 ? this.tr("why.b.sun_no_battery", { parts: n.join(", ") }) : `${n.join(", ")}.`;
			s.push(b`<li class="wb">
          <span class="wbar" style="background:var(--z-solar)"></span>
          <div>
            <b
              >${this.tr(e.day === o ? "why.b.sun_today" : "why.b.sun_day", {
				day: N(`${e.day}T12:00:00Z`, this.locale, this.timeZone),
				kwh: t(e.kwh)
			})}</b
            ><br />
            <span class="muted">${r}</span>
          </div>
        </li>`);
		}
		n.find((e) => e.code === "no_grid_charge") && !t.some((e) => e.action === "charge") && s.push(b`<li class="wb">
          <span
            class="bar"
            style="background:${L("charge")};opacity:.35"
          ></span>
          <div>
            <b>${this.tr("why.b.no_grid_charge_title")}</b><br />
            <span class="muted">${this.tr("why.b.no_grid_charge")}</span>
          </div>
        </li>`);
		let c = n.find((e) => e.code === "buffer_used");
		c && a.has(i(c.from)) && s.push(b`<li class="wb">
          <span
            class="wbar"
            style="background:${L("deliver")};opacity:.6"
          ></span>
          <div>
            <b
              >${this.tr("why.b.buffer_used_title", { time: this.when(c.from) })}</b
            ><br />
            <span class="muted"
              >${this.tr(c.refill_at ? "why.b.buffer_used" : "why.b.buffer_used_no_refill", {
			kwh: A(c.kwh, this.locale, 1),
			buffer: j(c.buffer_pct, this.locale),
			time: c.refill_at ? this.when(c.refill_at) : ""
		})}</span
            >
          </div>
        </li>`);
		let l = /* @__PURE__ */ new Map();
		for (let e of n) {
			if (e.code !== "make_room" || !e.kwh || e.by && !a.has(i(e.by))) continue;
			let t = `${e.reason}|${e.by ? i(e.by) : ""}`, n = l.get(t) ?? {
				reason: e.reason,
				kwh: 0,
				by: null
			};
			n.kwh += e.kwh, e.by && (!n.by || e.by < n.by) && (n.by = e.by), l.set(t, n);
		}
		let u = [...l.values()].filter((e) => e.kwh >= .1).sort((e, t) => (e.by ?? "").localeCompare(t.by ?? "")).map(({ reason: e, ...t }) => b`<p class="why-foot">
            ${this.tr(`why.b.room_foot_${e}`, {
			kwh: A(t.kwh, this.locale, 1),
			time: t.by ? this.when(t.by) : ""
		})}
          </p>`), d = n.filter((e) => e.code === "day_saving" && a.has(e.day));
		return b`<article class="card">
      <h2>${this.tr(`why.title_${this.period}`)}</h2>
      ${e.reason && this.period !== "tomorrow" ? b`<p class="text why-now">${e.reason[this.uiLang]}</p>` : C}
      <ul class="why wbs">
        ${s}
      </ul>
      ${u}
      ${d.map((e) => b`<p class="why-foot">
            ${this.tr(e.day === o ? "why.b.saving_today" : "why.b.saving_day", {
			day: N(`${e.day}T12:00:00Z`, this.locale, this.timeZone),
			cost: O(e.cost, this.locale),
			without: O(e.cost_no_battery, this.locale),
			saving: O(e.cost_no_battery - e.cost, this.locale)
		})}
          </p>`)}
    </article>`;
	}
	renderWhy(e) {
		let t = this.renderWhyBlocks(e);
		if (t) return t;
		let n = [];
		e.reason && this.period !== "tomorrow" && n.push(e.reason[this.uiLang]);
		let r = this.shownBlocks(e).filter((e) => !e.indicative), i = r.filter((e) => e.action === "charge").sort((e, t) => e.price - t.price)[0];
		i ? n.push(this.tr("why.cheapest", {
			time: this.range(i),
			price: O(i.price, this.locale)
		})) : r.length && n.push(this.tr("why.no_charge"));
		let a = vt(e.quarters, this.period, this.timeZone).filter((e) => !e.past);
		for (let e of [!0, !1]) {
			let t = Ft(r.filter((t) => P(t.start, this.clockMs, this.timeZone) === e), a);
			t && n.push(this.tr("why.solar", {
				day: e ? "" : `${this.tr("blocks.tomorrow")} `,
				from: M(t.start, this.locale, this.timeZone),
				to: M(t.end, this.locale, this.timeZone),
				kwh: A(t.kwh, this.locale)
			}));
		}
		let o = bt(a)?.max;
		if (o && o.action === "deliver") {
			let e = `${P(o.start, this.clockMs, this.timeZone) ? "" : `${this.tr("blocks.tomorrow")} `}${M(o.start, this.locale, this.timeZone)}`;
			n.push(this.tr("why.peak", {
				time: e,
				price: O(o.buy, this.locale)
			}));
		}
		return a.some((e) => e.indicative) && n.push(this.tr("why.indicative")), b`<article class="card">
      <h2>${this.tr(`why.title_${this.period}`)}</h2>
      <ul class="why">
        ${n.map((e) => b`<li>${e}</li>`)}
      </ul>
    </article>`;
	}
	renderNow(e) {
		let t = e.action ?? "standby", n = Gn(e), r = n !== null && Math.abs(n) >= 10 ? ` · ${k(n, this.locale).replace(" ", "\xA0")}` : "", i = e.grid_w === null ? [] : Wn(qn(e, "computed").paths), a = zn(e.reason_code);
		return b`<article class="card">
      <div class="label">
        <span class="dot" style="background:${L(t)}"></span
        >${this.tr("now.title")}
      </div>
      <div class="now-top">
        <div class="big">
          ${e.action ? this.tr(`action.${t}`) + r : this.tr("now.waiting")}
        </div>
        ${e.grid_w === null ? C : this.renderP1(e.grid_w, e.live ? null : e.grid_measured_w ?? null, e.battery_w)}
      </div>
      ${i.length ? this.renderNowRows(i) : C}
      ${this.renderAirco(e)} ${this.renderCurtail(e)}
      ${e.curtail?.writing === !1 && e.curtail.wanted !== null && e.curtail.wanted !== void 0 ? b`<p class="nownote">
              ${this.tr("now.curtail_shadow", { pct: Math.round(e.curtail.wanted) })}
            </p>` : C}
      ${a !== "hide" && e.reason ? b`<p class=${a === "warn" ? "nownote warn" : "nownote"}>
              ${e.reason[this.uiLang]}
            </p>` : C}
      ${e.live ? C : b`<div class="foot"><span>${this.tr("now.shadow_note")}</span></div>`}
    </article>`;
	}
	renderCurtail(e) {
		let t = e.curtail;
		if (!t?.active || t.writing === !1) return C;
		let n = [];
		return t.export_blocked && n.push([this.tr("now.curtail_sets"), this.tr("now.curtail_no_export")]), (t.inverters ?? []).forEach((e, t) => {
			if (!e.curtailed && !e.off) return;
			let r = e.name || this.tr("settings.inverters.name_n", { n: t + 1 });
			n.push([r, e.off ? this.tr("now.curtail_off") : e.percent === null ? e.kind === "export_limit" ? this.tr("now.curtail_no_export") : this.tr("now.curtail_off") : this.tr("now.curtail_pct", { pct: Math.round(e.percent) })]);
		}), n.length ? b`<div class="curtailed">
      <div class="ct">${this.tr("now.curtail_title")}</div>
      ${n.map(([e, t]) => b`<div class="crow"><span>${e}</span><b>${t}</b></div>`)}
    </div>` : C;
	}
	renderAirco(e) {
		let t = ft(e.excluded, this.uiLang, this.locale);
		if (!t) return C;
		let n = t.icon === "heat" ? x`<path d="M12 3c1 3 4 4.5 4 8.5a4 4 0 0 1-8 0c0-2 1-3 2-4 0 2 1 3 2 3 0-3-1-5 0-7.5Z"/>` : t.icon === "cool" ? x`<path d="M12 3v18M4.2 7.5l15.6 9M4.2 16.5l15.6-9M9.5 4.5 12 7l2.5-2.5M9.5 19.5 12 17l2.5 2.5"/>` : C;
		return b`<p class=${t.allowed ? "airco allowed" : "airco"}>
      ${t.icon ? b`<svg viewBox="0 0 24 24" aria-hidden="true">${n}</svg>` : C}
      <span
        >${t.text}${t.estimate ? b` <span
                class="estimate"
                tabindex="0"
                title=${t.estimate}
                aria-label=${`${this.tr("airco.estimate")}: ${t.estimate}`}
                >${this.tr("airco.estimate")}</span
              >` : C}${t.pending ? b` <span
                class="estimate"
                tabindex="0"
                title=${this.tr("airco.pending_more")}
                aria-label=${`${this.tr("airco.pending")}: ${this.tr("airco.pending_more")}`}
                >${this.tr("airco.pending")}</span
              >` : C}${t.detail ? b`<span class="adetail">${t.detail}</span>` : C}</span
      >
    </p>`;
	}
	renderNowRows(e) {
		let t = {
			solar_house: "var(--z-solar)",
			battery_house: "var(--z-deliver)",
			grid_house: "var(--z-import)",
			to_battery: "var(--z-charge)",
			to_grid: "var(--z-export)"
		}, n = (e) => e === "sun_grid" ? `${this.tr("house.src_sun")} + ${this.tr("house.src_grid").toLowerCase()}` : e === "sun_batt" ? `${this.tr("house.src_sun")} + ${this.tr("house.src_batt").toLowerCase()}` : this.tr(`house.src_${e}`), r = (e) => b`<tr class=${e.w >= 1 ? "" : "zero"}>
        <th scope="row">
          <span class="sw" style="background:${t[e.key]}"></span
          >${n(e.from)} → ${this.tr(`house.dst_${e.to}`)}
        </th>
        <td>${D(e.w, this.locale, 0)} W</td>
      </tr>`;
		return b`<table class="nowrows">
      <tbody>
        ${e.slice(0, 3).map(r)}
      </tbody>
      <tbody class="out">
        ${e.slice(3).map(r)}
      </tbody>
    </table>`;
	}
	renderP1(e, t, n = null) {
		let r = Un(e, this.locale), i = t === null ? null : Un(t, this.locale).text, a = i === null ? "" : this.tr("now.p1_computed_hint").replace("{measured}", i);
		return b`<div class="p1 ${r.kind}">
      <strong>${r.text}</strong>
      <span>${this.tr(`now.p1_${r.kind}`)}</span>
      ${i === null ? C : b`<span
              class="measured"
              tabindex="0"
              title=${a}
              aria-label=${a}
              >${this.tr("now.p1_computed")} ·
              ${n === null ? `${this.tr("now.p1_measured")} ${i}` : this.tr("now.p1_measured_both", {
			grid: i,
			battery: Un(n, this.locale).text
		})}</span
            >`}
    </div>`;
	}
	renderBattery(e) {
		if (e.soc === null) return b`<article class="card">
        <div class="label">${this.tr("battery.title")}</div>
        <p class="text">${this.tr("battery.unknown")}</p>
      </article>`;
		let t = Math.max(0, Math.min(100, e.soc)), n = Math.max(0, e.buffer_pct), r = e.sets_total <= 1 ? e.sets_online >= 1 ? this.tr("battery.set") : this.tr("battery.set_offline") : this.tr("battery.sets", {
			online: e.sets_online,
			total: e.sets_total
		});
		return b`<article class="card">
      <div class="label">${this.tr("battery.title")}</div>
      <div class="big-row">
        <span class="big t-${rn(t)}">${j(t, this.locale)}</span>
        ${e.energy_kwh !== null && e.capacity_kwh !== null ? b`<span class="muted"
                >${this.tr("battery.of", {
			energy: A(e.energy_kwh, this.locale),
			capacity: A(e.capacity_kwh, this.locale)
		})}</span
              >` : C}
      </div>
      <div
        class="bar"
        role="meter"
        aria-valuemin="0"
        aria-valuemax="100"
        aria-valuenow=${Math.round(t)}
        aria-label=${this.tr("battery.title")}
      >
        <div class="fill" style=${on(t)}></div>
        ${n > 0 ? b`<div
                class="buffer"
                style="left:${e.min_soc}%;width:${Math.min(n, 100 - e.min_soc)}%"
              ></div>` : C}
        <div class="mark" style="left:${e.min_soc}%"></div>
        <div class="mark" style="left:${e.max_soc}%"></div>
      </div>
      ${this.renderEta(e)}
      <div class="foot">
        <span
          >${this.tr("battery.limits", {
			min: Math.round(e.min_soc),
			max: Math.round(e.max_soc)
		})}${n > 0 ? ` · ${this.tr("battery.buffer", { value: Math.round(n) })}` : ""}</span
        >
        ${this.renderRte()}
        <span>${r}</span>
      </div>
    </article>`;
	}
	renderEta(e) {
		let t = Yn(e);
		if (!t) return C;
		let n = Math.floor(t.minutes / 60), r = t.minutes % 60, i = t.minutes >= 2880 ? this.tr("battery.eta_days", { d: Math.round(t.minutes / 1440) }) : n > 0 ? this.tr("battery.eta_hm", {
			h: n,
			m: r
		}) : this.tr("battery.eta_m", { m: Math.max(1, r) }), a = new Date(Date.now() + t.minutes * 6e4), o = new Intl.DateTimeFormat(this.locale, {
			hour: "2-digit",
			minute: "2-digit",
			timeZone: this.timeZone,
			...t.minutes >= 720 ? { weekday: "short" } : {}
		}).format(a);
		return b`<p class="eta" title=${this.tr("battery.eta_title")}>
      <span class="eta-k">${this.tr(`battery.eta_${t.kind}`)}</span>
      ${i}<span class="muted">
        · ${this.tr("battery.eta_at", { time: o })}</span
      >
    </p>`;
	}
	renderRte() {
		let e = this.batteryDays?.week;
		if (!e) return C;
		let t = e.efficiency === null ? "–" : j(e.efficiency * 100, this.locale);
		return b`<span class="rte" title=${this.tr("battery.rte_title")}
      >${this.tr("battery.rte", { value: t })}
      <span class="muted"
        >· ${this.tr("sets.days_n", { n: e.efficiency_days ?? 7 })}</span
      ></span
    >`;
	}
	renderNext(e) {
		let t = e.plan, n = (e = "") => b`<div class="label">
        <span
          class="dot"
          style="background:${L(t?.next?.action)}"
        ></span
        >${this.tr("next.title")}${e}
      </div>`;
		if (!e.price_entity) return b`<article class="card">
        ${n()}
        <p class="text">${this.tr("next.no_price_source")}</p>
      </article>`;
		if (!t) return b`<article class="card">
        ${n()}
        <p class="text">${this.tr("status.loading")}</p>
      </article>`;
		if (t.state === "no_prices") {
			let e = t.no_prices_since ?? t.calculated_at;
			return b`<article class="card">
        ${n()}
        <p class="text warn">
          ${this.tr("next.no_prices", { time: e ? M(e, this.locale, this.timeZone) : "–" })}
        </p>
      </article>`;
		}
		let r = t.next, i = t.price_now ? b`<div class="foot">
          <span
            >${this.tr("next.price_now", { price: O(t.price_now.import, this.locale) })}</span
          >
        </div>` : C;
		if (!r) return b`<article class="card">
        ${n()}
        <p class="text">${this.tr("next.none")}</p>
        ${i}
      </article>`;
		let a = nt(r.start, this.clockMs), o = a <= 0 ? this.tr("next.now") : this.tr("next.in", { time: a >= 60 ? this.tr("next.hours", {
			h: Math.floor(a / 60),
			m: a % 60
		}) : this.tr("next.minutes", { m: a }) }), s = M(r.start, this.locale, this.timeZone), c = this.tr(`action.${r.action}`), l = P(r.start, this.clockMs, this.timeZone) ? this.tr("next.at", {
			time: s,
			action: c
		}) : this.tr("next.tomorrow", {
			time: s,
			action: c
		});
		return b`<article class="card">
      ${n(` · ${o}`)}
      <div class="big">${l}</div>
      <p class="text">${this.detail(t)}</p>
      ${r.indicative ? b`<p class="text muted">${this.tr("next.indicative")}</p>` : C}
      ${i}
    </article>`;
	}
	detail(e) {
		let t = e.next;
		if (!t) return "";
		let n = {
			kwh: A(t.kwh, this.locale),
			price: O(t.price, this.locale)
		};
		return this.tr(`next.${t.action}`, n);
	}
	static {
		this.styles = [Ht, u`
      :host {
        display: block;
        min-height: 100%;
        background: var(--z-bg);
        color: var(--z-text);
        font-family: var(--z-font);
        -webkit-font-smoothing: antialiased;
      }
      .page {
        min-height: 100vh;
        display: flex;
        flex-direction: column;
      }
      header {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 12px 28px;
        padding: 12px 32px;
        background: var(--z-card);
        border-bottom: 1px solid var(--z-border);
      }
      .brand {
        display: flex;
        align-items: center;
        gap: 10px;
        font-family: var(--z-font-head);
        font-weight: 700;
        font-size: 22px;
        letter-spacing: 0.12em;
      }
      .brand img {
        display: block;
        width: 32px;
        height: 32px;
      }
      nav {
        display: flex;
        flex-wrap: wrap;
        gap: 4px;
        flex: 1 1 auto;
      }
      .tab {
        min-height: 44px;
        padding: 0 16px;
        border: 0;
        border-radius: 999px;
        background: transparent;
        color: var(--z-text);
        font: inherit;
        font-size: 14px;
        cursor: pointer;
      }
      .tab:hover {
        background: var(--z-track);
      }
      .tab.active {
        background: var(--z-text);
        color: var(--z-on-text);
        font-weight: 600;
      }
      .tab:focus-visible {
        outline: 2px solid var(--z-charge);
        outline-offset: 2px;
      }
      .meta {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px 12px;
        font-size: 14px;
        color: var(--z-muted);
      }
      .chip {
        padding: 6px 12px;
        border-radius: 999px;
        border: 1px solid var(--z-border);
        color: var(--z-text);
      }
      .chip.live {
        background: var(--z-text);
        color: var(--z-on-text);
        border-color: var(--z-text);
      }
      button.chip,
      select.chip {
        font: inherit;
        font-size: inherit;
        background: var(--z-card);
        min-height: 36px;
        cursor: pointer;
      }
      button.chip.live {
        background: var(--z-text);
      }
      select.chip {
        padding-right: 28px;
      }
      .sr {
        position: absolute;
        width: 1px;
        height: 1px;
        overflow: hidden;
        clip: rect(0 0 0 0);
      }
      .livewrap {
        position: relative;
      }
      .popover {
        position: absolute;
        right: 0;
        top: calc(100% + 8px);
        z-index: 5;
        width: min(320px, 85vw);
        box-sizing: border-box;
        padding: 14px 16px;
        border-radius: 12px;
        background: var(--z-card);
        border: 1px solid var(--z-border);
        box-shadow: 0 6px 24px rgba(0, 0, 0, 0.18);
        font-size: 14px;
        line-height: 1.5;
        text-align: left;
      }
      .popover p {
        margin: 6px 0;
        color: var(--z-muted);
      }
      .popover ul {
        margin: 0 0 6px;
        padding-left: 18px;
        color: var(--z-warn-text);
      }
      .popover .row {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        align-items: center;
      }
      .popover .row {
        justify-content: flex-end;
        margin-top: 8px;
      }
      .popover button {
        min-height: 44px;
        padding: 0 16px;
        border-radius: 10px;
        font: inherit;
        font-size: 14px;
        font-weight: 600;
        cursor: pointer;
      }
      .ghost {
        border: 1px solid var(--z-border);
        background: var(--z-card);
        color: var(--z-text);
      }
      .primary {
        border: 0;
        background: var(--z-text);
        color: var(--z-on-text);
      }
      .banner .link {
        margin-left: 8px;
        border: 0;
        background: none;
        color: inherit;
        font: inherit;
        font-weight: 600;
        text-decoration: underline;
        cursor: pointer;
      }
      :disabled {
        opacity: 0.6;
        cursor: not-allowed;
      }
      .version {
        color: var(--z-muted);
        font-size: 13px;
        font-variant-numeric: tabular-nums;
        white-space: nowrap;
      }
      .chip.update {
        background: var(--z-charge);
        border-color: var(--z-charge);
        color: #fff;
      }
      .chip.warn {
        background: var(--z-warn-bg);
        border-color: var(--z-warn-bg);
        color: var(--z-warn-text);
      }
      .popover a {
        color: inherit;
      }
      @media (max-width: 900px) {
        /* The header wraps: the version button can be at the left edge. */
        .verwrap .popover {
          right: auto;
          left: 0;
        }
      }
      .nowrows {
        width: 100%;
        border-collapse: collapse;
        font-variant-numeric: tabular-nums;
        font-size: 14px;
      }
      .nowrows th {
        text-align: left;
        font-weight: 400;
        padding: 2px 0;
        white-space: nowrap;
      }
      .nowrows td {
        text-align: right;
        padding: 2px 0;
        white-space: nowrap;
      }
      .nowrows tbody.out tr:first-child th,
      .nowrows tbody.out tr:first-child td {
        border-top: 1px solid var(--z-border);
        padding-top: 6px;
      }
      .nowrows tbody:not(.out) tr:last-child th,
      .nowrows tbody:not(.out) tr:last-child td {
        padding-bottom: 6px;
      }
      .nowrows tr.zero {
        color: var(--z-muted);
        opacity: 0.75;
      }
      .nowrows .sw {
        display: inline-block;
        width: 8px;
        height: 8px;
        border-radius: 2px;
        margin-right: 8px;
      }
      .flows {
        margin: 0;
        display: flex;
        flex-direction: column;
        gap: 2px;
        line-height: 1.5;
      }
      .nownote {
        margin: 10px 0 0;
        font-size: 13px;
        color: var(--z-muted);
      }
      .nownote.warn {
        color: var(--z-warn-text);
      }
      .curtailed {
        margin-top: 10px;
        padding-top: 8px;
        border-top: 1px solid var(--z-border);
        font-size: 14px;
      }
      .curtailed .ct {
        color: #ff8a8a;
        font-weight: 600;
        margin-bottom: 2px;
      }
      .curtailed .crow {
        display: flex;
        justify-content: space-between;
        gap: 12px;
      }
      .curtailed .crow b {
        color: #ff8a8a;
        font-weight: 600;
      }
      main {
        flex: 1;
        width: 100%;
        max-width: 1376px;
        margin: 0 auto;
        box-sizing: border-box;
        padding: 24px 32px 40px;
        display: flex;
        flex-direction: column;
        gap: 20px;
      }
      .banner {
        padding: 12px 16px;
        border-radius: 12px;
        background: var(--z-warn-bg);
        color: var(--z-warn-text);
        font-size: 14px;
        line-height: 1.5;
      }
      .banner.info {
        background: var(--z-info-bg);
        color: var(--z-text);
      }
      .cards {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
        gap: 16px;
      }
      .cards.stale,
      .duo.stale,
      zephyr-prices-plan.stale,
      zephyr-sets.stale,
      zephyr-settings.stale {
        opacity: 0.6;
        pointer-events: none;
      }
      .duo {
        display: flex;
        flex-wrap: wrap;
        gap: 16px;
      }
      .duo > .card {
        flex: 1 1 420px;
      }
      h2 {
        margin: 0;
        font-family: var(--z-font-head);
        font-size: 20px;
      }
      .blocks,
      .why {
        margin: 0;
        padding: 0;
        list-style: none;
        font-size: 14px;
        line-height: 1.5;
      }
      .blocks li {
        display: grid;
        grid-template-columns: minmax(110px, auto) 4px 1fr auto;
        align-items: center;
        gap: 12px;
        padding: 10px 0;
        border-top: 1px solid var(--z-border);
      }
      .blocks .when {
        font-weight: 600;
        font-variant-numeric: tabular-nums;
        white-space: nowrap;
      }
      .blocks .swatch {
        width: 4px;
        height: 24px;
        border-radius: 2px;
      }
      @media (max-width: 700px) {
        .blocks li {
          grid-template-columns: 4px 1fr auto;
          grid-template-areas: "sw when when" "sw what detail";
          gap: 2px 12px;
        }
        .blocks .when {
          grid-area: when;
        }
        .blocks .swatch {
          grid-area: sw;
          height: 100%;
        }
        .blocks .what {
          grid-area: what;
        }
        .blocks .detail {
          grid-area: detail;
        }
      }
      .blocks .detail {
        color: var(--z-muted);
        font-variant-numeric: tabular-nums;
        text-align: right;
      }
      .blocks .sun {
        display: block;
        color: var(--z-solar-text, var(--z-muted));
        font-size: 12px;
      }
      .blocks .sun::before {
        content: "";
        display: inline-block;
        width: 7px;
        height: 7px;
        margin-right: 5px;
        border-radius: 50%;
        background: var(--z-solar);
        vertical-align: 1px;
      }
      .blocks em {
        color: var(--z-muted);
        font-style: normal;
      }
      .why {
        display: flex;
        flex-direction: column;
        gap: 10px;
      }
      .why.wbs {
        gap: 14px;
      }
      .why li.wb {
        display: grid;
        grid-template-columns: 6px 1fr;
        gap: 12px;
        padding-left: 0;
      }
      .why li.wb::before {
        display: none;
      }
      .why li.wb .wbar {
        display: block;
        border-radius: 3px;
      }
      .why li.wb .muted {
        color: var(--z-muted);
      }
      .why-now {
        margin: 0 0 14px;
      }
      .why-foot {
        margin: 16px 0 0;
        padding-top: 12px;
        border-top: 1px solid var(--z-line, rgba(127, 127, 127, 0.2));
        font-size: 13px;
        color: var(--z-muted);
      }
      .why li {
        padding-left: 18px;
        position: relative;
      }
      .why li::before {
        content: "";
        position: absolute;
        left: 4px;
        top: 0.6em;
        width: 6px;
        height: 6px;
        border-radius: 50%;
        background: var(--z-muted);
      }
      .card {
        background: var(--z-card);
        border: 1px solid var(--z-border);
        border-radius: 16px;
        padding: 20px;
        display: flex;
        flex-direction: column;
        gap: 10px;
        min-width: 0;
      }
      .skeleton {
        min-height: 150px;
        background: linear-gradient(
          90deg,
          var(--z-card),
          var(--z-track),
          var(--z-card)
        );
        background-size: 200% 100%;
        animation: shimmer 1.4s linear infinite;
      }
      @keyframes shimmer {
        to {
          background-position: -200% 0;
        }
      }
      @media (prefers-reduced-motion: reduce) {
        .skeleton {
          animation: none;
        }
      }
      .coming {
        color: var(--z-muted);
        font-size: 15px;
      }
      .label {
        display: flex;
        align-items: center;
        gap: 8px;
        font-size: 12px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: var(--z-muted);
      }
      .dot {
        width: 10px;
        height: 10px;
        border-radius: 50%;
        flex: none;
      }
      .big {
        font-family: var(--z-font-head);
        font-size: 26px;
        font-weight: 700;
        font-variant-numeric: tabular-nums;
      }
      .now-top {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        gap: 12px;
      }
      /* The title may break over two lines; the P1 block stays on the right (04-12). */
      .now-top .big {
        flex: 1 1 auto;
        min-width: 0;
      }
      .now-top .p1 {
        flex: 0 0 auto;
      }
      .p1 {
        text-align: right;
        line-height: 1.15;
        white-space: nowrap;
      }
      .p1 strong {
        display: block;
        font-family: var(--z-font-head);
        font-size: 20px;
        font-variant-numeric: tabular-nums;
      }
      .p1 .measured {
        display: block;
        font-size: 11px;
        color: var(--z-muted);
        cursor: help;
      }
      .p1 span {
        font-size: 12px;
        color: var(--z-muted);
      }
      .p1.import strong {
        color: var(--z-import);
      }
      .p1.export strong {
        color: var(--z-export);
      }
      .rte {
        color: var(--z-text);
      }
      .big-row {
        display: flex;
        flex-wrap: wrap;
        align-items: baseline;
        gap: 4px 10px;
      }
      .text {
        margin: 0;
        font-size: 14px;
        line-height: 1.5;
        color: var(--z-muted);
      }
      .airco {
        margin: 0;
        display: flex;
        align-items: flex-start;
        gap: 8px;
        line-height: 1.5;
        font-size: 14px;
        font-weight: 600;
        color: var(--z-text);
      }
      .airco .adetail {
        display: block;
        font-size: 13px;
        font-weight: 400;
        color: var(--z-muted);
      }
      .airco.allowed {
        font-weight: 400;
        color: var(--z-muted);
      }
      .airco svg {
        width: 18px;
        height: 18px;
        fill: none;
        stroke: currentColor;
        stroke-width: 1.8;
        stroke-linecap: round;
        stroke-linejoin: round;
        flex: none;
        margin-top: 1px;
      }
      .estimate {
        white-space: nowrap;
        padding: 2px 8px;
        border-radius: 999px;
        background: var(--z-info-bg);
        font-size: 11px;
        font-weight: 600;
        cursor: help;
      }
      .text.warn {
        color: var(--z-warn-text);
        background: var(--z-warn-bg);
        padding: 10px 12px;
        border-radius: 10px;
      }
      .muted {
        font-size: 14px;
        color: var(--z-muted);
      }
      .eta {
        margin: 10px 0 0;
        font-size: 14px;
      }
      .eta-k {
        color: var(--z-muted);
        margin-right: 4px;
      }
      .foot {
        margin-top: auto;
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        gap: 4px 12px;
        font-size: 13px;
        color: var(--z-muted);
        font-variant-numeric: tabular-nums;
      }
      .bar {
        position: relative;
        height: 12px;
        background: var(--z-track);
        border-radius: 6px;
        overflow: hidden;
      }
      .fill {
        height: 100%;
        background: var(--z-text);
        border-radius: 6px;
      }
      .t-low {
        color: var(--z-soc-low, #e06c6c);
      }
      .t-mid {
        color: var(--z-soc-mid, #e3c45a);
      }
      .t-good {
        color: var(--z-soc-good, #5fb37f);
      }
      .buffer {
        position: absolute;
        top: 0;
        bottom: 0;
        background: repeating-linear-gradient(
          45deg,
          var(--z-hold-a) 0 3px,
          transparent 3px 6px
        );
        opacity: 0.8;
      }
      .mark {
        position: absolute;
        top: 0;
        bottom: 0;
        border-left: 2px solid var(--z-card);
      }
      @media (max-width: 700px) {
        header {
          padding: 10px 16px;
        }
        main {
          padding: 16px;
        }
      }
    `];
	}
};
R([T({ attribute: !1 })], $.prototype, "hass", void 0), R([T({ type: Boolean })], $.prototype, "narrow", void 0), R([T({ attribute: !1 })], $.prototype, "panel", void 0), R([E()], $.prototype, "now", void 0), R([E()], $.prototype, "status", void 0), R([E()], $.prototype, "view", void 0), R([E()], $.prototype, "clockMs", void 0), R([E()], $.prototype, "planView", void 0), R([E()], $.prototype, "setsView", void 0), R([E()], $.prototype, "selfUse", void 0), R([E()], $.prototype, "smallPower", void 0), R([E()], $.prototype, "forecastQuality", void 0), R([E()], $.prototype, "batteryDays", void 0), R([E()], $.prototype, "settingsView", void 0), R([E()], $.prototype, "period", void 0), R([E()], $.prototype, "eventsView", void 0), R([E()], $.prototype, "savingsView", void 0), R([E()], $.prototype, "stroomView", void 0), R([E()], $.prototype, "appliancesView", void 0), R([E()], $.prototype, "openGroup", void 0), R([E()], $.prototype, "planCheck", void 0), R([E()], $.prototype, "confirmLive", void 0), R([E()], $.prototype, "confirmUpdate", void 0), R([E()], $.prototype, "controlBusy", void 0), R([E()], $.prototype, "controlError", void 0), R([E()], $.prototype, "pendingMode", void 0), $ = R([r("zephyr-panel")], $);
export { $ as ZephyrPanel };
