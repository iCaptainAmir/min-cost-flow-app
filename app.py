from flask import Flask, render_template, request, jsonify, url_for
import heapq
import networkx as nx
import matplotlib
matplotlib.use('Agg')  # مهم: برای اجرا در سرور بدون محیط گرافیکی
import matplotlib.pyplot as plt
import os
import time

# --- کلاس Edge برای تعریف یال‌ها (بدون تغییر) ---
class Edge:
    def __init__(self, to, rev, capacity, cost):
        self.to = to
        self.rev = rev
        self.capacity = capacity
        self.cost = cost

# --- کلاس MinCostFlow با قابلیت تولید گزارش آموزشی ---
class MinCostFlow:
    def __init__(self, N):
        self.N = N
        self.graph = [[] for _ in range(N)]

    def add_edge(self, fr, to, capacity, cost):
        forward = Edge(to, len(self.graph[to]), capacity, cost)
        backward = Edge(fr, len(self.graph[fr]), 0, -cost)
        self.graph[fr].append(forward)
        self.graph[to].append(backward)

    def min_cost_flow(self, s, t, max_flow, log):
        """ متد اصلی الگوریتم که اکنون یک لیست log برای ثبت مراحل دریافت می‌کند """
        log.append(f"▶️ شروع الگوریتم: یافتن مسیری برای ارسال جریان {max_flow} از گره {s} به {t}.")
        
        N = self.N
        INF = float('inf')
        h = [0] * N
        res = 0
        flow = 0
        iteration = 1

        while flow < max_flow:
            log.append(f"--- 🔁 شروع مرحله {iteration} ---")
            log.append(f"🔍 جستجو برای یافتن یک مسیر افزایش‌دهنده با استفاده از الگوریتم دایکسترا.")

            dist = [INF] * N
            dist[s] = 0
            que = [(0, s)]
            prevv = [-1] * N
            preve = [-1] * N
            
            while que:
                cost, v = heapq.heappop(que)
                if dist[v] < cost: continue
                for i, e in enumerate(self.graph[v]):
                    if e.capacity > 0 and dist[e.to] > dist[v] + e.cost + h[v] - h[e.to]:
                        dist[e.to] = dist[v] + e.cost + h[v] - h[e.to]
                        prevv[e.to] = v
                        preve[e.to] = i
                        heapq.heappush(que, (dist[e.to], e.to))
            
            if dist[t] == INF:
                log.append("❌ هیچ مسیر افزایش‌دهنده دیگری با ظرفیت باقی‌مانده یافت نشد.")
                return None

            path_str = f"{t}"
            curr = t
            while curr != s:
                curr = prevv[curr]
                path_str = f"{curr} → " + path_str
            log.append(f"✅ مسیر پیدا شد: {path_str}")

            for v in range(N):
                if dist[v] != INF: h[v] += dist[v]
            
            d = max_flow - flow
            v = t
            while v != s:
                d = min(d, self.graph[prevv[v]][preve[v]].capacity)
                v = prevv[v]
            
            log.append(f"💧 حداکثر جریان قابل ارسال در این مسیر: {d} واحد.")
            
            flow += d
            res += d * h[t]
            log.append(f"💰 هزینه این مرحله: {d} × {h[t]} = {d*h[t]}. هزینه کل تا اینجا: {res}.")
            
            v = t
            while v != s:
                e = self.graph[prevv[v]][preve[v]]
                e.capacity -= d
                self.graph[v][e.rev].capacity += d
                v = prevv[v]
            log.append(f"🛠️ ظرفیت یال‌های باقی‌مانده در گراف کمکی به‌روزرسانی شد.")
            iteration += 1
            
        log.append(f"🎉 الگوریتم با موفقیت به پایان رسید. جریان کل {flow} واحد ارسال شد.")
        return res

# --- بخش Flask برای مدیریت وب اپلیکیشن ---
app = Flask(__name__)
STATIC_FOLDER = 'static'
os.makedirs(STATIC_FOLDER, exist_ok=True) # ساخت خودکار پوشه در صورت عدم وجود
app.config['UPLOAD_FOLDER'] = STATIC_FOLDER

@app.route('/')
def index():
    """صفحه اصلی و تنها صفحه اپلیکیشن را نمایش می‌دهد"""
    return render_template('index.html')

@app.route('/api/calculate', methods=['POST'])
def calculate_api():
    """
    این یک API است. داده را به صورت JSON دریافت، محاسبه و نتیجه را به صورت JSON برمی‌گرداند.
    """
    try:
        data = request.json
        n = int(data['n'])
        s = int(data['s'])
        t = int(data['t'])
        D = int(data['D'])
        edges_list = data['edges']

        mcf = MinCostFlow(n)
        graph_nx = nx.DiGraph()

        for edge in edges_list:
            if all(edge.values()): # اطمینان از اینکه ردیف خالی نیست
                u, v, cap, cost = int(edge['from']), int(edge['to']), int(edge['capacity']), int(edge['cost'])
                if u >= n or v >= n:
                    return jsonify({'success': False, 'error': f'گره {u} یا {v} خارج از محدوده است (تعداد کل گره‌ها {n} است).'}), 400
                mcf.add_edge(u, v, cap, cost)
                graph_nx.add_edge(u, v)

        log = []
        result = mcf.min_cost_flow(s, t, D, log)

        # رسم و ذخیره گراف
        plt.figure(figsize=(8, 6))
        pos = nx.spring_layout(graph_nx, seed=42)
        nx.draw(graph_nx, pos, with_labels=True, node_size=1500, node_color="#89f7fe", font_size=10, font_weight="bold", arrowsize=20, edge_color="#ffffff")
        plt.gca().set_facecolor("#1d355700") # پس زمینه شفاف
        unique_filename = f'graph_{int(time.time())}.png'
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        plt.savefig(filepath, transparent=True)
        plt.close()
        image_url = url_for('static', filename=unique_filename)
        
        if result is None:
            return jsonify({'success': False, 'error': 'امکان ارسال جریان کامل وجود ندارد.', 'log': log})
        else:
            return jsonify({'success': True, 'cost': result, 'imageUrl': image_url, 'log': log})

    except Exception as e:
        return jsonify({'success': False, 'error': f'خطایی در پردازش رخ داد: {str(e)}'}), 500

# if __name__ == '__main__':
#     app.run(debug=True)
