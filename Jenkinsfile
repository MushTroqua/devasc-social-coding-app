pipeline {
    agent any

    environment {
WEBEX_ACCESS_TOKEN = credentials('webex-bot-token') 
WEBEX_ROOM_ID = credentials('webex-room-id') 
GITHUB_TOKEN = credentials('github-pat-token') 
        GITHUB_OWNER       = 'MushTroqua'
        GITHUB_REPO        = 'devasc-social-coding-app'
    }

    stages {
        stage('Checkout Code') {
            steps {
                checkout scm
            }
        }

        stage('Install Dependencies') {
            steps {
                sh '''
                    python3 -m venv venv
                    . venv/bin/activate
                    pip install --upgrade pip
                    pip install -r requirements.txt
                '''
            }
        }

        stage('Run Pytest Unit Tests') {
            steps {
                sh '''
                    . venv/bin/activate
                    pytest -v --junitxml=test-results.xml
                '''
            }
            post {
                always {
                    junit 'test-results.xml'
                }
            }
        }

        stage('Verify API Startup & Health') {
            steps {
                sh '''
                    . venv/bin/activate
                    python app.py &
                    APP_PID=$!
                    sleep 2
                    curl -f http://127.0.0.1:5000/api/health
                    kill $APP_PID
                '''
            }
        }

        stage('Announce Deployment on Webex') {
            when {
                branch 'main'
            }
            steps {
                script {
                    env.GIT_AUTHOR = sh(script: "git log -1 --pretty=format:'%an'", returnStdout: true).trim()
                    env.GIT_COMMIT_MSG = sh(script: "git log -1 --pretty=format:'%s'", returnStdout: true).trim()
                    sh '''
                        . venv/bin/activate
                        python -m services.webex_notifier
                    '''
                }
            }
        }
    }

    post {
        success {
            echo "Pipeline succeeded: Unit tests passed and Webex Teams notified."
        }
        failure {
            echo "Pipeline failed: Deployment halted before Webex announcement."
        } 
    }
}
