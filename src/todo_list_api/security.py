from pwdlib import PasswordHash

pwd_context = PasswordHash.recommended()


def get_password_hash(senha: str) -> str:
    """Gera o hash Argon2 seguro de uma senha em texto puro."""
    return pwd_context.hash(senha)


def verify_password(senha: str, senha_hash: str) -> bool:
    """Verifica se a senha em texto puro corresponde ao hash armazenado."""
    return pwd_context.verify(senha, senha_hash)
