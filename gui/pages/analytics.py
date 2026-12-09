"""Analytics summaries and Matplotlib visualizations."""
import customtkinter as ctk
from datetime import date, timedelta
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from aquasense.reports import ChartBuilder
from aquasense.models import AquaSenseError
from .. import theme
from .base import BasePage
from .common import panel, button, status, show_error

class AnalyticsPage(BasePage):
    title = "Data Analytics"

    def build(self):
        bar=ctk.CTkFrame(self,fg_color="transparent");bar.pack(fill="x",padx=28,pady=(0,10))
        self.period=ctk.CTkOptionMenu(bar,values=["Last 7 days","Last 30 days","This month","All records"],command=lambda _:self.refresh())
        self.period.set("Last 30 days");self.period.pack(side="left")
        button(bar,"Refresh",self.refresh,width=100).pack(side="left",padx=10)
        summary=panel(self,"Consumption summary");summary.pack(fill="x",padx=28,pady=(0,10))
        self.summary_text=ctk.CTkLabel(summary,text="",font=theme.font(13),text_color=theme.TITLE,justify="left")
        self.summary_text.pack(anchor="w",padx=16,pady=14)
        self.quality_box=panel(self,"Water-quality statistics");self.quality_box.pack(fill="x",padx=28,pady=(0,10))
        self.quality_text=ctk.CTkLabel(self.quality_box,text="",font=theme.font(12),text_color=theme.TITLE,justify="left")
        self.quality_text.pack(anchor="w",padx=16,pady=(0,14))
        self.chart_box=panel(self,"Consumption trend")
        self.chart_box.pack(fill="both",expand=True,padx=28,pady=(0,18))
        self.canvas=None

    def _dates(self):
        today=date.today(); choice=self.period.get()
        if choice=="Last 7 days":return today-timedelta(days=6),today
        if choice=="Last 30 days":return today-timedelta(days=29),today
        if choice=="This month":return today.replace(day=1),today
        return None,None

    def refresh(self):
        try:
            start,end=self._dates()
            usage=self.core.analytics.consumption_df(start,end)
            readings=self.core.analytics.readings_df(start,end)
            s=self.core.analytics.consumption_summary(usage)
            high=s['highest']; low=s['lowest']
            self.summary_text.configure(text=(f"Days logged: {s['days']}     Total: {s['total']:,.1f} L     Daily average: {s['average']:,.1f} L\n"
                f"Highest: {high[1]:,.1f} L on {high[0]}     Lowest: {low[1]:,.1f} L on {low[0]}" if s['days'] else "No consumption records are available for this period."))
            stats=self.core.analytics.quality_stats(readings)
            if stats.empty: qtext="No water-quality readings are available for this period."
            else:
                qtext="Parameter                 Average       Minimum       Maximum       Readings       Outside limits\n"
                qtext += "\n".join(f"{r['Parameter']:<20} {r['Average']:>8} {r['Minimum']:>13} {r['Maximum']:>13} {r['Readings']:>13} {r['Out of limits']:>17}" for _,r in stats.iterrows())
            self.quality_text.configure(text=qtext)
            fig=ChartBuilder.consumption_chart(usage,title="Daily consumption (litres)",size=(8,3.0))
            if self.canvas:self.canvas.get_tk_widget().destroy()
            self.canvas=FigureCanvasTkAgg(fig,master=self.chart_box);self.canvas.draw()
            self.canvas.get_tk_widget().pack(fill="both",expand=True,padx=10,pady=8)
        except AquaSenseError as exc:show_error(exc)
