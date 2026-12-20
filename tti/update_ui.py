"""Manual, anonymous GitHub checks. URLs are fixed, including download destinations."""
import json
from PySide6.QtCore import QUrl
from PySide6.QtNetwork import QNetworkAccessManager,QNetworkRequest,QNetworkReply
from PySide6.QtWidgets import QDialog,QVBoxLayout,QLabel,QPushButton,QHBoxLayout
from tti.compatibility import VERSION,updates

REPO='deadlyfishes/tti-sp-configurator-app'
URLS={'manifest':f'https://raw.githubusercontent.com/{REPO}/main/versions.json',
      'release':f'https://api.github.com/repos/{REPO}/releases/latest'}


class UpdateDialog(QDialog):
    def __init__(self,parent):
        super().__init__(parent)
        self.setWindowTitle('Compatibility and updates')
        self.setMinimumWidth(530)
        self.network=QNetworkAccessManager(self)
        self.results={}
        self.mission=parent.model.compatibility if parent.model else None
        layout=QVBoxLayout(self)
        layout.addWidget(QLabel(f'Configurator v{VERSION}',objectName='heading'))
        if self.mission:
            m=self.mission
            layout.addWidget(QLabel((m.build+'  •  ' if m.build else '')+m.state))
            layout.addWidget(QLabel(m.detail))
        self.result=QLabel('Checking GitHub…')
        self.result.setWordWrap(True)
        layout.addWidget(self.result)
        buttons=QHBoxLayout()
        layout.addLayout(buttons)
        for title,url in [('Configurator',f'https://github.com/{REPO}'),
                          ('TTI missions','https://throughtheinferno.com/single-player-missions/')]:
            button=QPushButton(title)
            button.clicked.connect(lambda _,target=url:parent.deck.open_link(target))
            buttons.addWidget(button)
        buttons.addStretch()
        close=QPushButton('Close')
        close.clicked.connect(self.reject)
        buttons.addWidget(close)
        for key,url in URLS.items():
            req=QNetworkRequest(QUrl(url))
            req.setRawHeader(b'User-Agent',b'TTI-Mission-Configurator')
            req.setTransferTimeout(9000)
            reply=self.network.get(req)
            reply.finished.connect(lambda r=reply,k=key:self.receive(k,r))

    def receive(self,key,reply):
        result=None
        try:
            if reply.error()==QNetworkReply.NoError and reply.bytesAvailable()<=262144:
                obj=json.loads(bytes(reply.readAll()))
                if isinstance(obj,dict):
                    result=obj.get('tag_name') if key=='release' else obj
        except (ValueError,RecursionError):
            pass
        reply.deleteLater()
        self.results[key]=result
        if len(self.results)==len(URLS):
            try:
                lines=updates(self.results['manifest'],self.mission,self.results['release'])
                if not self.results['release']:
                    lines.append('No GitHub release found or release service unavailable.')
                self.result.setText('\n\n'.join(lines))
            except (KeyError,ValueError,TypeError):
                self.result.setText('Could not verify the published version information.')
