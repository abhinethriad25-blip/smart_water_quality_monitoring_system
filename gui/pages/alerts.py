"""Alert history and acknowledgement."""
import customtkinter as ctk
from aquasense.models import AquaSenseError
from aquasense.config import STATUS_ACTIVE, STATUS_ACKNOWLEDGED
from .. import theme
from .base import BasePage
from .common import panel, button, status, table, add_row, show_error

class AlertsPage(BasePage):
    title="Automatic Alerts"

    def build(self):
        top=ctk.CTkFrame(self,fg_color="transparent");top.pack(fill="x",padx=28,pady=(0,12))
        self.active_label=ctk.CTkLabel(top,text="Active alerts: —",font=theme.font(17,True),text_color=theme.BAD_COLOR);self.active_label.pack(side="left")
        self.filter=ctk.CTkOptionMenu(top,values=["All","Active","Acknowledged"],command=lambda _:self.refresh());self.filter.pack(side="right")
        box=panel(self,"Alert history");box.pack(fill="both",expand=True,padx=28,pady=(0,18))
        self.body,self.widths=table(box,["ID","Date and time","Type","Description","Status","Action"],[1,2,1,5,1,1],450)
        ctk.CTkLabel(box,text="Alerts are generated automatically when water-quality values exceed configured safe limits or daily consumption rises unusually.",text_color=theme.MUTED,wraplength=850).pack(anchor="w",padx=14,pady=(0,12))

    def refresh(self):
        try:
            self.active_label.configure(text=f"Active alerts: {self.core.alerts.active_count()}")
            choice=self.filter.get()
            status_filter={"Active":STATUS_ACTIVE,"Acknowledged":STATUS_ACKNOWLEDGED}.get(choice)
            alerts=self.core.alerts.history(status=status_filter)
            for child in self.body.winfo_children():child.destroy()
            for i,a in enumerate(alerts):
                values=[a.alert_id,a.date_time.strftime("%d %b %Y %H:%M"),a.alert_type,a.description,a.status]
                action=(lambda row,aid=a.alert_id:button(row,"Acknowledge",lambda:self.acknowledge(aid),width=100).grid(row=0,column=5,padx=4,pady=4)) if a.status==STATUS_ACTIVE else None
                add_row(self.body,values,self.widths,i,action)
            if not alerts:status(self.body,"No alerts match this filter.").pack(pady=20)
        except AquaSenseError as exc:show_error(exc)

    def acknowledge(self,alert_id):
        try:self.core.alerts.acknowledge(alert_id);self.refresh()
        except AquaSenseError as exc:show_error(exc)
